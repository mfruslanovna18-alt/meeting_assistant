"""
Модуль для обработки документов разных форматов
Расположение: /src/rag/document_processor.py
"""

import os
import json
import hashlib
from pathlib import Path
from typing import List, Dict, Any, Optional
import PyPDF2
import logging
import re

logger = logging.getLogger(__name__)

class SimpleTextSplitter:
    """
    Простой сплиттер текста без зависимости от langchain
    """
    
    def __init__(self, chunk_size=500, chunk_overlap=100):
        """
        Инициализация сплиттера
        
        Args:
            chunk_size: размер чанка в символах
            chunk_overlap: перекрытие между чанками
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        logger.debug(f"SimpleTextSplitter инициализирован: chunk_size={chunk_size}, overlap={chunk_overlap}")
    
    def split_text(self, text: str) -> List[str]:
        """
        Разбивает текст на чанки заданного размера
        
        Args:
            text: исходный текст
        
        Returns:
            список чанков
        """
        if not text:
            return []
        
        # Очищаем текст от лишних пробелов
        text = re.sub(r'\s+', ' ', text).strip()
        
        # Разбиваем на предложения (по простым правилам)
        sentences = []
        current = ""
        
        for char in text:
            current += char
            if char in '.!?\n' and len(current) > 50:  # Минимальная длина предложения
                sentences.append(current.strip())
                current = ""
        
        if current.strip():
            sentences.append(current.strip())
        
        # Если предложений мало или они слишком длинные, используем простую нарезку
        if len(sentences) <= 3:
            return self._simple_split(text)
        
        # Группируем предложения в чанки
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            if len(current_chunk) + len(sentence) <= self.chunk_size:
                current_chunk += " " + sentence if current_chunk else sentence
            else:
                if current_chunk:
                    chunks.append(current_chunk)
                current_chunk = sentence
        
        if current_chunk:
            chunks.append(current_chunk)
        
        # Добавляем перекрытие
        if self.chunk_overlap > 0 and len(chunks) > 1:
            overlapped_chunks = []
            for i in range(len(chunks)):
                chunk = chunks[i]
                if i > 0:
                    # Добавляем немного предыдущего чанка
                    prev_chunk = chunks[i-1]
                    overlap_text = prev_chunk[-self.chunk_overlap:] if len(prev_chunk) > self.chunk_overlap else prev_chunk
                    chunk = overlap_text + " " + chunk
                overlapped_chunks.append(chunk)
            return overlapped_chunks
        
        return chunks
    
    def _simple_split(self, text: str) -> List[str]:
        """
        Простая нарезка текста по символам
        
        Args:
            text: исходный текст
        
        Returns:
            список чанков
        """
        chunks = []
        for i in range(0, len(text), self.chunk_size - self.chunk_overlap):
            chunk = text[i:i + self.chunk_size]
            if chunk:
                chunks.append(chunk)
        return chunks


class DocumentProcessor:
    """
    Обработка документов разных форматов для индексации
    Поддерживает: PDF, JSON, TXT, MD, PUML, BPMN
    """
    
    SUPPORTED_FORMATS = {
        '.txt': 'text',
        '.json': 'api',
        '.pdf': 'pdf',
        '.md': 'markdown',
        '.puml': 'diagram',
        '.bpmn': 'diagram',
        '.plantuml': 'diagram'
    }
    
    def __init__(self, chunk_size=500, chunk_overlap=100):
        """
        Инициализация с параметрами разбиения текста
        
        Args:
            chunk_size: размер чанка в символах
            chunk_overlap: перекрытие между чанками
        """
        self.text_splitter = SimpleTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )
        logger.info(f"DocumentProcessor инициализирован: chunk_size={chunk_size}, overlap={chunk_overlap}")
        logger.info(f"Поддерживаемые форматы: {', '.join(self.SUPPORTED_FORMATS.keys())}")
    
    def process_document(self, file_path: str) -> List[Dict[str, Any]]:
        """
        Основной метод обработки документа
        Определяет формат и вызывает соответствующий метод
        
        Args:
            file_path: путь к файлу
        
        Returns:
            список чанков с метаданными
        """
        file_path = Path(file_path)
        if not file_path.exists():
            logger.error(f"Файл не найден: {file_path}")
            raise FileNotFoundError(f"Файл не найден: {file_path}")
        
        ext = file_path.suffix.lower()
        logger.info(f"Обработка файла: {file_path}, расширение: {ext}")
        
        try:
            if ext == '.pdf':
                chunks = self._process_pdf(file_path)
            elif ext == '.json':
                chunks = self._process_json(file_path)
            elif ext in ['.txt', '.md']:
                chunks = self._process_text(file_path)
            elif ext in ['.puml', '.bpmn', '.plantuml']:
                chunks = self._process_diagram(file_path)
            else:
                logger.warning(f"Неподдерживаемый формат: {ext}")
                return []
            
            logger.info(f"Создано {len(chunks)} чанков из файла {file_path.name}")
            return chunks
            
        except Exception as e:
            logger.error(f"Ошибка при обработке {file_path}: {e}")
            # Возвращаем базовую информацию о файле как fallback
            return [{
                'text': f"Файл: {file_path.name}\nОшибка чтения: {str(e)}",
                'metadata': {
                    'source': str(file_path),
                    'type': 'unknown',
                    'filename': file_path.name,
                    'error': str(e),
                    'processed_at': str(Path(file_path).stat().st_mtime)
                }
            }]
    
    def _process_pdf(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Обработка PDF файлов с улучшенным извлечением текста
        
        Args:
            file_path: путь к PDF файлу
        
        Returns:
            список чанков с метаданными
        """
        text = ""
        metadata = {
            'source': str(file_path),
            'type': 'pdf',
            'filename': file_path.name,
            'processed_at': str(Path(file_path).stat().st_mtime)
        }
        
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                # Проверяем, зашифрован ли PDF
                if pdf_reader.is_encrypted:
                    logger.warning(f"PDF зашифрован, пробуем расшифровать: {file_path}")
                    try:
                        pdf_reader.decrypt('')
                    except Exception as e:
                        logger.error(f"Не удалось расшифровать PDF {file_path}: {e}")
                        # Возвращаем базовую информацию
                        return [{
                            'text': f"PDF файл зашифрован: {file_path.name}",
                            'metadata': {**metadata, 'pages': 0, 'encrypted': True}
                        }]
                
                metadata['pages'] = len(pdf_reader.pages)
                logger.info(f"PDF содержит {metadata['pages']} страниц")
                
                # Извлекаем текст со страниц с улучшенной обработкой
                extracted_pages = 0
                full_text_parts = []
                
                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        page_text = page.extract_text()
                        if page_text and page_text.strip():
                            # Очищаем текст страницы
                            page_text = self._clean_pdf_text(page_text)
                            full_text_parts.append(f"\n\n=== Страница {page_num + 1} ===\n{page_text}")
                            extracted_pages += 1
                    except Exception as e:
                        logger.warning(f"Ошибка извлечения текста со страницы {page_num + 1}: {e}")
                        continue
                
                text = "".join(full_text_parts)
                logger.info(f"Текст извлечен с {extracted_pages} из {metadata['pages']} страниц")
                
                if not text.strip():
                    logger.warning(f"PDF не содержит текста или текст не извлечен: {file_path}")
                    # Добавляем информацию о файле как fallback
                    text = f"PDF файл: {file_path.name}\nСтраниц: {metadata['pages']}\n"
                    text += f"Извлечено страниц с текстом: {extracted_pages}"
                    
                    # Пробуем извлечь метаданные PDF
                    if pdf_reader.metadata:
                        text += f"\n\nМетаданные PDF:\n"
                        for key, value in pdf_reader.metadata.items():
                            if value:
                                text += f"{key}: {value}\n"
                
                # Разбиваем на чанки
                chunks = self.text_splitter.split_text(text)
                
                # Создаем документы с метаданными
                documents = []
                for i, chunk in enumerate(chunks):
                    doc = {
                        'text': chunk,
                        'metadata': metadata.copy()
                    }
                    doc['metadata']['chunk_id'] = hashlib.md5(chunk.encode()).hexdigest()[:8]
                    doc['metadata']['chunk_index'] = i
                    doc['metadata']['extracted_pages'] = extracted_pages
                    documents.append(doc)
                
                logger.info(f"PDF обработан: {file_path.name}, чанков: {len(documents)}")
                return documents
                
        except Exception as e:
            logger.error(f"Критическая ошибка при обработке PDF {file_path}: {e}")
            # Возвращаем базовую информацию о файле
            return [{
                'text': f"PDF файл: {file_path.name}\nОшибка чтения: {str(e)}",
                'metadata': {**metadata, 'error': str(e)}
            }]
    
    def _clean_pdf_text(self, text: str) -> str:
        """
        Очищает текст, извлеченный из PDF
        
        Args:
            text: исходный текст из PDF
        
        Returns:
            очищенный текст
        """
        if not text:
            return ""
        
        # Заменяем множественные пробелы и переносы строк
        text = re.sub(r'\s+', ' ', text)
        
        # Восстанавливаем часто теряемые символы
        replacements = {
            r'þÿ': '',  # Специальные символы PDF
            r'': ' ',   # Пробелы в weird encoding
            r'': '1',
            r'': '2',
            r'': '3',
            r'': '4',
            r'': '5',
            r'': '6',
            r'': '7',
            r'': '8',
            r'': '9',
            r'': '0',
        }
        
        for old, new in replacements.items():
            text = text.replace(old, new)
        
        # Восстанавливаем структуру списков
        text = re.sub(r'(\d+)\.\s+', r'\1. ', text)
        text = re.sub(r'•\s+', '• ', text)
        
        return text.strip()
    
    def _process_json(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Обработка JSON файлов (особенно API контрактов)
        
        Args:
            file_path: путь к JSON файлу
        
        Returns:
            список чанков с метаданными
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Преобразуем JSON в читаемый текст
            if isinstance(data, dict):
                # Проверяем, похоже ли это на OpenAPI спецификацию
                if 'openapi' in data or 'swagger' in data or 'paths' in data:
                    text = self._format_openapi(data)
                    doc_type = 'openapi'
                else:
                    text = json.dumps(data, ensure_ascii=False, indent=2)
                    doc_type = 'json'
            else:
                text = json.dumps(data, ensure_ascii=False, indent=2)
                doc_type = 'json'
            
            # Метаданные
            metadata = {
                'source': str(file_path),
                'type': 'api',
                'api_type': doc_type,
                'filename': file_path.name,
                'processed_at': str(Path(file_path).stat().st_mtime)
            }
            
            # Добавляем название API если есть
            if isinstance(data, dict):
                if 'info' in data and 'title' in data['info']:
                    metadata['api_name'] = data['info']['title']
                elif 'name' in data:
                    metadata['api_name'] = data['name']
            
            # Подсчитываем количество эндпоинтов для OpenAPI
            if doc_type == 'openapi' and isinstance(data, dict) and 'paths' in data:
                endpoint_count = len(data['paths'])
                metadata['endpoints'] = endpoint_count
                logger.info(f"OpenAPI содержит {endpoint_count} эндпоинтов")
            
            # Разбиваем на чанки
            chunks = self.text_splitter.split_text(text)
            
            documents = []
            for i, chunk in enumerate(chunks):
                doc = {
                    'text': chunk,
                    'metadata': metadata.copy()
                }
                doc['metadata']['chunk_id'] = hashlib.md5(chunk.encode()).hexdigest()[:8]
                doc['metadata']['chunk_index'] = i
                documents.append(doc)
            
            logger.info(f"JSON обработан: {file_path.name}, чанков: {len(documents)}")
            return documents
            
        except json.JSONDecodeError as e:
            logger.error(f"Ошибка парсинга JSON {file_path}: {e}")
            # Пробуем обработать как текст
            return self._process_text(file_path)
        except Exception as e:
            logger.error(f"Ошибка при обработке JSON {file_path}: {e}")
            return []
    
    def _process_text(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Обработка текстовых файлов
        
        Args:
            file_path: путь к текстовому файлу
        
        Returns:
            список чанков с метаданными
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
            
            # Определяем подтип текстового файла
            doc_subtype = 'text'
            if 'требовани' in text.lower() or 'requirements' in text.lower():
                doc_subtype = 'requirements'
            elif 'спецификаци' in text.lower() or 'specification' in text.lower():
                doc_subtype = 'specification'
            
            metadata = {
                'source': str(file_path),
                'type': 'text',
                'subtype': doc_subtype,
                'filename': file_path.name,
                'processed_at': str(Path(file_path).stat().st_mtime),
                'size': len(text)
            }
            
            chunks = self.text_splitter.split_text(text)
            
            documents = []
            for i, chunk in enumerate(chunks):
                doc = {
                    'text': chunk,
                    'metadata': metadata.copy()
                }
                doc['metadata']['chunk_id'] = hashlib.md5(chunk.encode()).hexdigest()[:8]
                doc['metadata']['chunk_index'] = i
                documents.append(doc)
            
            logger.info(f"Текстовый файл обработан: {file_path.name}, чанков: {len(documents)}")
            return documents
            
        except Exception as e:
            logger.error(f"Ошибка при обработке текста {file_path}: {e}")
            return []
    
    def _process_diagram(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Обработка диаграмм (PlantUML, BPMN)
        
        Args:
            file_path: путь к файлу диаграммы
        
        Returns:
            список чанков с метаданными
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Определяем тип диаграммы
            diagram_type = 'unknown'
            title = ''
            
            if '@startuml' in content:
                diagram_type = 'plantuml'
                # Извлекаем заголовок
                title_match = re.search(r'title\s+(.+?)[\n\r]', content, re.IGNORECASE)
                if title_match:
                    title = title_match.group(1).strip()
                
                if '|' in content:  # Признак BPMN в PlantUML
                    diagram_type = 'bpmn'
                    
                    # Извлекаем участников процесса
                    participants = set(re.findall(r'\|([^|]+)\|', content))
                    if participants:
                        logger.info(f"Найдены участники процесса: {', '.join(participants)}")
            
            metadata = {
                'source': str(file_path),
                'type': 'diagram',
                'diagram_type': diagram_type,
                'filename': file_path.name,
                'title': title,
                'processed_at': str(Path(file_path).stat().st_mtime),
                'size': len(content)
            }
            
            # Для диаграмм не разбиваем на чанки, храним целиком
            documents = [{
                'text': content,
                'metadata': metadata
            }]
            
            logger.info(f"Диаграмма обработана: {file_path.name}, тип: {diagram_type}")
            return documents
            
        except Exception as e:
            logger.error(f"Ошибка при обработке диаграммы {file_path}: {e}")
            return []
    
    def _format_openapi(self, data: dict) -> str:
        """
        Форматирование OpenAPI спецификации в читаемый текст
        
        Args:
            data: словарь с OpenAPI спецификацией
        
        Returns:
            отформатированный текст
        """
        lines = []
        
        # Информация об API
        if 'info' in data:
            info = data['info']
            lines.append(f"# API: {info.get('title', 'Без названия')}")
            lines.append(f"Версия: {info.get('version', 'Не указана')}")
            if 'description' in info:
                lines.append(f"Описание: {info['description']}")
            lines.append("")
        
        # Серверы
        if 'servers' in data:
            lines.append("## Серверы:")
            for server in data['servers']:
                url = server.get('url', '')
                desc = server.get('description', '')
                lines.append(f"  • {url} - {desc}")
            lines.append("")
        
        # Эндпоинты
        if 'paths' in data:
            lines.append("## Эндпоинты:")
            for path, methods in data['paths'].items():
                for method, details in methods.items():
                    lines.append(f"\n### {method.upper()} {path}")
                    if 'summary' in details:
                        lines.append(f"Кратко: {details['summary']}")
                    if 'description' in details:
                        lines.append(f"Описание: {details['description']}")
                    
                    # Параметры
                    if 'parameters' in details:
                        lines.append("Параметры:")
                        for param in details['parameters']:
                            required = " (обязательный)" if param.get('required') else ""
                            lines.append(f"  - {param['name']}: {param.get('description', '')}{required}")
                    
                    # Тело запроса
                    if 'requestBody' in details:
                        lines.append("Тело запроса:")
                        if 'description' in details['requestBody']:
                            lines.append(f"  {details['requestBody']['description']}")
                    
                    # Ответы
                    if 'responses' in details:
                        lines.append("Ответы:")
                        for code, response in details['responses'].items():
                            desc = response.get('description', '')
                            lines.append(f"  • {code}: {desc}")
        
        # Схемы данных
        if 'components' in data and 'schemas' in data['components']:
            lines.append("\n## Схемы данных:")
            for schema_name, schema in data['components']['schemas'].items():
                lines.append(f"\n### {schema_name}")
                if 'description' in schema:
                    lines.append(f"Описание: {schema['description']}")
                
                # Обязательные поля
                required_fields = schema.get('required', [])
                if required_fields:
                    lines.append(f"Обязательные поля: {', '.join(required_fields)}")
                
                # Свойства
                if 'properties' in schema:
                    lines.append("Свойства:")
                    for prop_name, prop in schema['properties'].items():
                        prop_type = prop.get('type', 'unknown')
                        required = " (обязательный)" if prop_name in required_fields else ""
                        desc = prop.get('description', '')
                        lines.append(f"  - {prop_name} ({prop_type}): {desc}{required}")
        
        return "\n".join(lines)
    
    def process_directory(self, directory_path: str, recursive: bool = True) -> List[Dict[str, Any]]:
        """
        Обработка всех документов в директории
        
        Args:
            directory_path: путь к директории
            recursive: рекурсивный обход поддиректорий
        
        Returns:
            список всех чанков из всех файлов
        """
        directory = Path(directory_path)
        if not directory.exists():
            raise FileNotFoundError(f"Директория не найдена: {directory}")
        
        all_chunks = []
        processed_files = 0
        failed_files = 0
        
        # Собираем все файлы
        if recursive:
            files = directory.rglob('*')
        else:
            files = directory.glob('*')
        
        for file_path in files:
            if file_path.is_file():
                ext = file_path.suffix.lower()
                if ext in self.SUPPORTED_FORMATS:
                    try:
                        logger.info(f"Обработка файла {processed_files + failed_files + 1}: {file_path}")
                        chunks = self.process_document(file_path)
                        if chunks:
                            all_chunks.extend(chunks)
                            processed_files += 1
                            logger.info(f"✓ Файл обработан: {file_path}, получено {len(chunks)} чанков")
                        else:
                            failed_files += 1
                            logger.warning(f"✗ Файл не дал чанков: {file_path}")
                    except Exception as e:
                        failed_files += 1
                        logger.error(f"✗ Ошибка при обработке {file_path}: {e}")
        
        logger.info(f"Обработка директории завершена. Всего: {processed_files + failed_files} файлов, "
                   f"успешно: {processed_files}, ошибок: {failed_files}, всего чанков: {len(all_chunks)}")
        return all_chunks
    
    def get_document_info(self, file_path: str) -> Dict[str, Any]:
        """
        Получает информацию о документе без полной обработки
        
        Args:
            file_path: путь к файлу
        
        Returns:
            информация о документе
        """
        file_path = Path(file_path)
        if not file_path.exists():
            return {'error': 'Файл не найден'}
        
        ext = file_path.suffix.lower()
        info = {
            'filename': file_path.name,
            'extension': ext,
            'size': file_path.stat().st_size,
            'modified': str(file_path.stat().st_mtime),
            'type': self.SUPPORTED_FORMATS.get(ext, 'unknown')
        }
        
        # Дополнительная информация для разных типов
        if ext == '.pdf':
            try:
                with open(file_path, 'rb') as f:
                    pdf = PyPDF2.PdfReader(f)
                    info['pages'] = len(pdf.pages)
                    info['encrypted'] = pdf.is_encrypted
                    if pdf.metadata:
                        info['metadata'] = dict(pdf.metadata)
            except Exception as e:
                info['pdf_error'] = str(e)
        
        elif ext == '.json':
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        if 'openapi' in data:
                            info['api_type'] = 'openapi'
                            if 'paths' in data:
                                info['endpoints'] = len(data['paths'])
                        elif 'swagger' in data:
                            info['api_type'] = 'swagger'
            except Exception as e:
                info['json_error'] = str(e)
        
        return info


# Тестирование
if __name__ == "__main__":
    # Настройка логирования для теста
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    processor = DocumentProcessor()
    
    # Тест с примером JSON
    test_json = {
        "info": {
            "title": "Test API",
            "version": "1.0.0"
        },
        "paths": {
            "/test": {
                "get": {
                    "summary": "Test endpoint"
                }
            }
        }
    }
    
    # Сохраняем тестовый файл
    test_file = Path("./test_api.json")
    with open(test_file, 'w', encoding='utf-8') as f:
        json.dump(test_json, f, ensure_ascii=False, indent=2)
    
    # Обрабатываем
    print(f"\n🔍 Тест обработки JSON:")
    chunks = processor.process_document(test_file)
    print(f"   Получено чанков: {len(chunks)}")
    if chunks:
        print(f"   Первый чанк: {chunks[0]['text'][:100]}...")
    
    # Удаляем тестовый файл
    test_file.unlink()
    
    # Тест обработки директории
    print(f"\n📁 Тест обработки директории documents:")
    if Path("./documents").exists():
        all_chunks = processor.process_directory("./documents")
        print(f"   Всего чанков из всех файлов: {len(all_chunks)}")
    else:
        print(f"   Директория documents не найдена")