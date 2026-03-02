"""
Модуль для умного поиска с анализом результатов
"""

from typing import Dict, Any, Optional, List
import logging
import json
import ollama
from datetime import datetime
from pathlib import Path
import re

logger = logging.getLogger(__name__)

class SmartSearch:
    """
    Умный поиск с анализом найденных документов
    """
    
    def __init__(self, retriever, llm_model: str = "gemma3:27b"):
        self.retriever = retriever
        self.llm_model = llm_model
        
    def search_and_analyze(self, query: str, doc_type: Optional[str] = None) -> Dict[str, Any]:
        """
        Выполняет поиск и анализирует результаты
        """
        
        # 1. Сначала ищем релевантные документы
        results = self.retriever.retrieve_structured(
            query,
            n_results=5,
            doc_type=doc_type
        )
        
        if not results:
            return {
                "success": False,
                "error": "Ничего не найдено",
                "answer": "По вашему запросу ничего не найдено."
            }
        
        # 2. Анализируем найденные документы с помощью LLM
        answer = self._analyze_results(query, results)
        
        # 3. Формируем структурированный ответ
        return {
            "success": True,
            "query": query,
            "answer": answer,
            "sources": [
                {
                    "file": r['metadata'].get('filename', 'Unknown'),
                    "relevance": r.get('relevance', 0)
                }
                for r in results[:3]
            ]
        }
    
    def _analyze_results(self, query: str, results: List[Dict]) -> str:
        """Анализирует результаты и формирует ответ"""
        
        # Подготавливаем контекст из результатов
        context_parts = []
        for i, r in enumerate(results[:3], 1):
            source = r['metadata'].get('filename', 'Unknown')
            text = r['text']
            
            # Для JSON документов пытаемся извлечь структуру
            if source.endswith('.json'):
                try:
                    # Пробуем найти в тексте информацию об ошибках/статусах
                    if 'responses' in text:
                        # Извлекаем блоки с responses
                        responses_block = self._extract_responses(text)
                        if responses_block:
                            text = responses_block
                except:
                    pass
            
            context_parts.append(f"Документ {i} ({source}):\n{text}\n")
        
        context = "\n---\n".join(context_parts)
        
        # Формируем промпт для анализа
        prompt = f"""
        Ты - эксперт по анализу API документации. Ответь на вопрос пользователя, 
        используя информацию из предоставленных документов.
        
        Вопрос: {query}
        
        Документы для анализа:
        {context}
        
        Твоя задача:
        1. Внимательно изучи документы
        2. Найди конкретную информацию, относящуюся к вопросу
        3. Дай точный и структурированный ответ
        4. Если информация отсутствует, так и скажи
        
        Ответ должен быть:
        - Конкретным (перечисли найденные статусы/методы)
        - Структурированным (используй списки)
        - С ссылками на конкретные документы
        
        Твой ответ:
        """
        
        try:
            response = ollama.generate(
                model=self.llm_model,
                prompt=prompt,
                options={
                    "temperature": 0.1,
                    "top_p": 0.9,
                    "num_predict": 1024
                }
            )
            
            return response['response'].strip()
            
        except Exception as e:
            logger.error(f"Ошибка при анализе: {e}")
            return "Произошла ошибка при анализе результатов."
    
    def _extract_responses(self, text: str) -> str:
        """Извлекает информацию об ответах (responses) из JSON"""
        lines = text.split('\n')
        responses_lines = []
        in_responses = False
        
        for line in lines:
            if '"responses"' in line:
                in_responses = True
                responses_lines.append(line)
            elif in_responses:
                responses_lines.append(line)
                if '}' in line and '}' not in line.split('}')[0]:
                    in_responses = False
        
        if responses_lines:
            return '\n'.join(responses_lines)
        return text

    def search_api_status_codes(self, api_name: str) -> Dict[str, Any]:
        """
        Специализированный поиск статус кодов для API
        """
        # Ищем документ по имени API
        query = f"{api_name}"
        results = self.retriever.retrieve_structured(
            query,
            n_results=3,
            doc_type="api"
        )
        
        if not results:
            return {
                "success": False,
                "message": f"API {api_name} не найден"
            }
        
        # Получаем полный текст документа (нужно объединить все чанки)
        full_text = ""
        for result in results:
            full_text += result['text'] + "\n"
        
        # Анализируем статус коды
        status_codes = self._extract_all_status_codes(full_text)
        
        # Извлекаем информацию об эндпоинтах
        endpoints = self._extract_endpoints(full_text)
        
        return {
            "success": True,
            "api_name": api_name,
            "status_codes": status_codes,
            "endpoints": endpoints
        }
    
    def _extract_all_status_codes(self, text: str) -> List[Dict[str, Any]]:
        """
        Извлекает все статус коды с их описаниями из текста
        """
        status_codes = []
        
        # Паттерн для поиска статус кодов в JSON
        # Ищем "200": { "description": "..." }
        pattern = r'"(\d{3})"\s*:\s*{\s*"description":\s*"([^"]+)"'
        matches = re.findall(pattern, text)
        
        for code, description in matches:
            status_codes.append({
                "code": code,
                "description": description,
                "type": self._get_status_type(code)
            })
        
        # Если не нашли через паттерн, ищем просто упоминания статусов
        if not status_codes:
            # Ищем все трехзначные числа, которые могут быть статусами
            codes = set(re.findall(r'"(\d{3})"', text))
            for code in sorted(codes):
                if code[0] in ['2', '4', '5']:  # Только HTTP статусы
                    status_codes.append({
                        "code": code,
                        "description": self._get_default_description(code),
                        "type": self._get_status_type(code)
                    })
        
        return sorted(status_codes, key=lambda x: x['code'])
    
    def _get_status_type(self, code: str) -> str:
        """Определяет тип статус кода"""
        if code.startswith('2'):
            return "✅ Успех"
        elif code.startswith('4'):
            return "❌ Ошибка клиента"
        elif code.startswith('5'):
            return "⚠️ Ошибка сервера"
        else:
            return "📝 Информационный"
    
    def _get_default_description(self, code: str) -> str:
        """Возвращает стандартное описание для статус кода"""
        descriptions = {
            "200": "OK - успешный запрос",
            "201": "Created - ресурс создан",
            "204": "No Content - нет содержимого",
            "400": "Bad Request - неверный запрос",
            "401": "Unauthorized - не авторизован",
            "403": "Forbidden - доступ запрещен",
            "404": "Not Found - ресурс не найден",
            "409": "Conflict - конфликт",
            "422": "Unprocessable Entity - необрабатываемая сущность",
            "500": "Internal Server Error - внутренняя ошибка сервера"
        }
        return descriptions.get(code, f"HTTP {code}")
    
    def _extract_endpoints(self, text: str) -> List[Dict[str, Any]]:
        """
        Извлекает информацию об эндпоинтах
        """
        endpoints = []
        
        # Паттерн для поиска эндпоинтов
        lines = text.split('\n')
        current_path = None
        current_method = None
        
        for i, line in enumerate(lines):
            # Ищем путь
            path_match = re.search(r'"([\/a-zA-Z\-{}]+)"\s*:\s*{', line)
            if path_match and not line.strip().startswith('"responses"'):
                current_path = path_match.group(1)
            
            # Ищем метод
            method_match = re.search(r'"((get|post|put|delete|patch|head|options))"\s*:', line.lower())
            if method_match and current_path:
                current_method = method_match.group(1).upper()
                
                # Ищем описание метода
                description = ""
                for j in range(i, min(i+5, len(lines))):
                    if '"summary"' in lines[j] or '"description"' in lines[j]:
                        desc_match = re.search(r'"([^"]+)"\s*:\s*"([^"]+)"', lines[j])
                        if desc_match:
                            description = desc_match.group(2)
                            break
                
                endpoints.append({
                    "path": current_path,
                    "method": current_method,
                    "description": description
                })
        
        return endpoints


    def search_api_details(self, api_name: str, detail_type: str) -> Dict[str, Any]:
        """
        Поиск детальной информации по API
        
        Args:
            api_name: Имя API
            detail_type: Тип деталей (status_codes, endpoints, schemas)
        """
        # Ищем документ по имени API
        results = self.retriever.retrieve_structured(
            api_name,
            n_results=5,
            doc_type="api"
        )
        
        if not results:
            return {
                "success": False,
                "message": f"API {api_name} не найден"
            }
        
        # Объединяем все чанки
        full_text = ""
        for result in results:
            full_text += result['text'] + "\n"
        
        if detail_type == "status_codes":
            return {
                "success": True,
                "api_name": api_name,
                "detail_type": "status_codes",
                "data": self._extract_all_status_codes(full_text)
            }
        elif detail_type == "endpoints":
            return {
                "success": True,
                "api_name": api_name,
                "detail_type": "endpoints",
                "data": self._extract_endpoints(full_text)
            }
        elif detail_type == "schemas":
            return {
                "success": True,
                "api_name": api_name,
                "detail_type": "schemas",
                "data": self._extract_schemas(full_text)
            }
        else:
            return {
                "success": False,
                "message": f"Неизвестный тип деталей: {detail_type}"
            }
    
    def _extract_schemas(self, text: str) -> List[Dict[str, Any]]:
        """Извлекает схемы данных из JSON"""
        schemas = []
        
        # Ищем блок schemas
        if '"schemas"' in text:
            # Простой парсинг для извлечения имен схем
            lines = text.split('\n')
            in_schemas = False
            
            for line in lines:
                if '"schemas"' in line:
                    in_schemas = True
                    continue
                
                if in_schemas:
                    # Ищем имя схемы
                    schema_match = re.search(r'"([a-zA-Z0-9_]+)"\s*:', line)
                    if schema_match and not '"properties"' in line and not '"required"' in line:
                        schema_name = schema_match.group(1)
                        schemas.append({
                            "name": schema_name,
                            "type": "object"
                        })
                    
                    # Выходим из schemas после закрывающей скобки
                    if '}' in line and len(line.strip()) == 1:
                        if schemas:
                            break
        
        return schemas


    def comprehensive_api_analysis(self, api_name: str) -> Dict[str, Any]:
        """
        Комплексный анализ API
        """
        results = self.retriever.retrieve_structured(
            api_name,
            n_results=5,
            doc_type="api"
        )
        
        if not results:
            return {
                "success": False,
                "message": f"API {api_name} не найден"
            }
        
        full_text = ""
        for result in results:
            full_text += result['text'] + "\n"
        
        return {
            "success": True,
            "api_name": api_name,
            "status_codes": self._extract_all_status_codes(full_text),
            "endpoints": self._extract_endpoints(full_text),
            "schemas": self._extract_schemas(full_text)
        }