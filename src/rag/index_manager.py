"""
Модуль для управления индексацией
"""

from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging
import json

logger = logging.getLogger(__name__)

class IndexManager:
    def __init__(self, processor, vector_store, embeddings_model):
        self.processor = processor
        self.vector_store = vector_store
        self.embeddings_model = embeddings_model
        self.index_log = []
        self.log_file = Path("./rag_data/index_log.json")
        self._load_index_log()
    
    def _load_index_log(self):
        if self.log_file.exists():
            try:
                with open(self.log_file, 'r', encoding='utf-8') as f:
                    self.index_log = json.load(f)
            except:
                self.index_log = []
    
    def _save_index_log(self):
        try:
            self.log_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.log_file, 'w', encoding='utf-8') as f:
                json.dump(self.index_log, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"Ошибка сохранения лога: {e}")
    
    def index_file(self, file_path: str, force_reindex: bool = False) -> Dict[str, Any]:
        """Индексирует один файл"""
        file_path = Path(file_path)
        
        if not file_path.exists():
            return {'success': False, 'error': 'Файл не найден'}
        
        if not force_reindex and self._is_file_indexed(file_path):
            return {'success': True, 'status': 'already_indexed', 'file': str(file_path)}
        
        try:
            chunks = self.processor.process_document(file_path)
            if not chunks:
                return {'success': False, 'error': 'Не удалось обработать файл', 'file': str(file_path)}
            
            texts = [c['text'] for c in chunks]
            embeddings = self.embeddings_model.embed_batch(texts)
            
            added = self.vector_store.add_documents(chunks, embeddings)
            
            log_entry = {
                'file': str(file_path),
                'timestamp': datetime.now().isoformat(),
                'chunks': added,
                'type': chunks[0]['metadata'].get('type', 'unknown')
            }
            self.index_log.append(log_entry)
            self._save_index_log()
            
            return {
                'success': True, 
                'chunks': added, 
                'file': str(file_path),
                'type': log_entry['type']
            }
        except Exception as e:
            logger.error(f"Ошибка: {e}")
            return {'success': False, 'error': str(e), 'file': str(file_path)}
    
    def index_directory(self, directory_path: str, recursive: bool = True, 
                       file_pattern: Optional[str] = None) -> Dict[str, Any]:
        """
        Индексирует все файлы в директории
        
        Args:
            directory_path: Путь к директории
            recursive: Рекурсивный обход поддиректорий
            file_pattern: Шаблон для фильтрации файлов (например, "*.pdf")
        
        Returns:
            Результаты индексации
        """
        directory = Path(directory_path)
        if not directory.exists():
            return {
                'success': False,
                'directory': str(directory_path),
                'error': 'Директория не найдена'
            }
        
        results = {
            'directory': str(directory_path),
            'recursive': recursive,
            'total_files': 0,
            'indexed_files': 0,
            'failed_files': 0,
            'total_chunks': 0,
            'details': []
        }
        
        # Собираем файлы для индексации
        if recursive:
            files = directory.rglob('*')
        else:
            files = directory.glob('*')
        
        # Фильтруем по поддерживаемым расширениям
        supported_extensions = ['.txt', '.json', '.pdf', '.md', '.puml', '.bpmn']
        files_to_index = []
        
        for f in files:
            if f.is_file() and f.suffix.lower() in supported_extensions:
                # Применяем паттерн если указан
                if file_pattern:
                    import fnmatch
                    if fnmatch.fnmatch(f.name, file_pattern):
                        files_to_index.append(f)
                else:
                    files_to_index.append(f)
        
        results['total_files'] = len(files_to_index)
        logger.info(f"Найдено {len(files_to_index)} файлов для индексации")
        print(f"\n📁 Найдено файлов для индексации: {len(files_to_index)}")
        
        # Индексируем каждый файл
        for i, file_path in enumerate(files_to_index, 1):
            print(f"   [{i}/{len(files_to_index)}] Обработка: {file_path.name}...")
            file_result = self.index_file(file_path)
            
            if file_result['success']:
                results['indexed_files'] += 1
                results['total_chunks'] += file_result.get('chunks', 0)
                print(f"      ✅ {file_result.get('chunks', 0)} чанков")
            else:
                results['failed_files'] += 1
                print(f"      ❌ {file_result.get('error', 'Ошибка')}")
            
            results['details'].append(file_result)
        
        logger.info(f"Индексация завершена: {results['indexed_files']} файлов, "
                   f"{results['total_chunks']} чанков, {results['failed_files']} ошибок")
        
        return results
    
    def _is_file_indexed(self, file_path: Path) -> bool:
        """Проверяет, индексировался ли файл ранее"""
        file_str = str(file_path)
        for entry in self.index_log:
            if entry['file'] == file_str:
                return True
        return False
    
    def get_indexed_files(self) -> List[Dict]:
        """Возвращает список проиндексированных файлов"""
        return self.index_log
    
    def get_index_stats(self) -> Dict:
        """Возвращает статистику индексации"""
        return {
            'total_files_indexed': len(self.index_log),
            'total_chunks': sum(e.get('chunks', 0) for e in self.index_log),
            'recent_indexes': sorted(self.index_log, key=lambda x: x['timestamp'], reverse=True)[:5]
        }
    
    def remove_from_index(self, file_path: str) -> bool:
        """Удаляет файл из индекса"""
        try:
            # Удаляем из векторного хранилища
            self.vector_store.delete_by_source(file_path)
            
            # Удаляем из лога
            self.index_log = [e for e in self.index_log if e['file'] != file_path]
            self._save_index_log()
            
            logger.info(f"Файл удален из индекса: {file_path}")
            return True
        except Exception as e:
            logger.error(f"Ошибка удаления: {e}")
            return False
    
    def clear_index(self) -> bool:
        """Очищает весь индекс"""
        try:
            self.vector_store.reset_collection()
            self.index_log = []
            self._save_index_log()
            logger.info("Индекс очищен")
            return True
        except Exception as e:
            logger.error(f"Ошибка очистки: {e}")
            return False