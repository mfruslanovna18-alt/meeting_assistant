"""
Модуль для анализа транскрипций с использованием RAG контекста
"""

from typing import Dict, Any, Optional, List
import logging
import json
import ollama
from datetime import datetime
from pathlib import Path
from .retriever import SmartRetriever

logger = logging.getLogger(__name__)

class RAGAnalyzer:
    """
    Анализ транскрипций с использованием контекста из базы знаний
    """
    
    ANALYSIS_TYPES = {
        "api": "🔌 API контракты",
        "requirements": "📋 Функциональные требования",
        "bpmn": "🔄 BPMN диаграммы",
        "architecture": "🏗️ Архитектурные решения",
        "entities": "📊 Сущности и атрибуты",
        "similar": "🔍 Похожие обсуждения"
    }
    
    def __init__(self, retriever: SmartRetriever, llm_model: str = "gemma3:27b"):
        self.retriever = retriever
        self.llm_model = llm_model
        self._check_ollama()
        logger.info(f"RAGAnalyzer инициализирован с моделью {llm_model}")
    
    def _check_ollama(self):
        try:
            ollama.list()
            logger.info("Ollama доступна")
        except Exception as e:
            logger.error(f"Ollama не доступна: {e}")
            print("\n⚠️ Ollama не запущена!")
    
    def _get_relevant_context(self, transcript: str, analysis_type: str, 
                             user_query: Optional[str] = None) -> Dict[str, Any]:
        """Получает релевантный контекст"""
        
        # Формируем улучшенный поисковый запрос
        if user_query:
            search_query = f"{user_query}\n\n{transcript[:500]}"
        else:
            # Извлекаем ключевые темы из транскрипции
            lines = transcript.split('\n')
            important_lines = [l for l in lines if len(l.strip()) > 20][:3]
            search_query = " ".join(important_lines)
        
        doc_type_map = {
            "api": "api",
            "requirements": "pdf",
            "bpmn": "diagram",
            "architecture": "pdf",
            "entities": "pdf",
            "similar": "text"
        }
        
        doc_type = doc_type_map.get(analysis_type)
        
        try:
            # Получаем структурированные результаты
            structured_results = self.retriever.retrieve_structured(
                search_query,
                n_results=3,
                doc_type=doc_type
            )
            
            # Формируем контекст
            context_parts = []
            sources = []
            
            for r in structured_results:
                metadata = r.get('metadata', {})
                source = {
                    'file': metadata.get('filename', 'Unknown'),
                    'type': metadata.get('type', 'unknown'),
                    'relevance': r.get('relevance', 0)
                }
                sources.append(source)
                
                # Добавляем информацию о документе
                context_parts.append(
                    f"Документ: {source['file']}\n"
                    f"Релевантность: {source['relevance']:.2%}\n"
                    f"Содержание:\n{r['text']}\n"
                )
            
            return {
                'text': "\n---\n".join(context_parts),
                'sources': sources,
                'has_context': len(structured_results) > 0
            }
            
        except Exception as e:
            logger.error(f"Ошибка получения контекста: {e}")
            return {
                'text': "",
                'sources': [],
                'has_context': False
            }
    
    def _build_prompt(self, transcript: str, context: Dict[str, Any], 
                     analysis_type: str, user_query: Optional[str] = None) -> str:
        """Строит улучшенный промпт"""
        
        prompts = {
            "requirements": """
                Ты - опытный системный аналитик. Проанализируй транскрипцию встречи и 
                существующие требования из базы знаний.
                
                Контекст из базы знаний (существующие требования и документы):
                {context}
                
                Транскрипция текущей встречи:
                {transcript}
                
                Запрос пользователя: {user_query}
                
                Твоя задача:
                1. ВНИМАТЕЛЬНО прочитай транскрипцию встречи - это основной источник информации
                2. Используй контекст из базы знаний только как справочную информацию
                3. Извлеки ТОЛЬКО те требования, которые ОБСУЖДАЛИСЬ на встрече
                4. Сравни их с существующими требованиями из базы знаний
                5. Определи, какие требования новые, а какие уже существуют
                
                Формат ответа (строго JSON):
                {{
                    "meeting_summary": "Краткое саммари встречи (2-3 предложения)",
                    "existing_requirements": [
                        {{
                            "id": "REQ-001",
                            "name": "Название требования",
                            "status": "существует/требует изменений",
                            "notes": "что нужно изменить"
                        }}
                    ],
                    "new_requirements": [
                        {{
                            "id": "REQ-002",
                            "name": "Название требования",
                            "description": "Описание",
                            "priority": "high/medium/low"
                        }}
                    ],
                    "conflicts": [],
                    "recommendations": ["Рекомендация 1", "Рекомендация 2"]
                }}
                
                ВАЖНО: Основывайся на транскрипции встречи, а не придумывай требования!
            """,
            
            "api": """
                Ты - опытный системный аналитик. Проанализируй транскрипцию встречи и 
                существующие API контракты из базы знаний.
                
                Контекст из базы знаний (существующие API):
                {context}
                
                Транскрипция текущей встречи:
                {transcript}
                
                Запрос пользователя: {user_query}
                
                Твоя задача:
                1. Найди в транскрипции обсуждения, связанные с API
                2. Определи, какие изменения нужны в существующих API
                3. Если нужны новые эндпоинты, опиши их
                
                Формат ответа (строго JSON):
                {{
                    "api_discussions": "Что обсуждалось по API",
                    "existing_apis": [],
                    "required_changes": [],
                    "new_endpoints": [],
                    "recommendations": []
                }}
            """
        }
        
        template = prompts.get(analysis_type, prompts["requirements"])
        
        return template.format(
            context=context['text'] if context['has_context'] else "Нет релевантного контекста",
            transcript=transcript,
            user_query=user_query or "Стандартный анализ"
        )
    
    def analyze(self, transcript: str, analysis_type: str, 
                user_query: Optional[str] = None) -> Dict[str, Any]:
        """Выполняет анализ с улучшенной обработкой"""
        
        if analysis_type not in self.ANALYSIS_TYPES:
            raise ValueError(f"Неподдерживаемый тип анализа")
        
        logger.info(f"Начинаем {analysis_type} анализ")
        
        # Получаем контекст
        context = self._get_relevant_context(transcript, analysis_type, user_query)
        
        # Строим промпт
        prompt = self._build_prompt(transcript, context, analysis_type, user_query)
        
        try:
            response = ollama.generate(
                model=self.llm_model,
                prompt=prompt,
                options={
                    "temperature": 0.1,
                    "top_p": 0.9,
                    "num_predict": 4096
                }
            )
            
            result_text = response['response']
            
            # Улучшенное извлечение JSON
            try:
                # Ищем JSON в ответе
                start_idx = result_text.find('{')
                end_idx = result_text.rfind('}') + 1
                
                if start_idx >= 0 and end_idx > start_idx:
                    json_str = result_text[start_idx:end_idx]
                    analysis_result = json.loads(json_str)
                else:
                    analysis_result = {"error": "Не удалось извлечь JSON", "raw_response": result_text}
            except json.JSONDecodeError:
                analysis_result = {"error": "Ошибка парсинга JSON", "raw_response": result_text}
            
            result = {
                "success": True,
                "analysis_type": analysis_type,
                "analysis_name": self.ANALYSIS_TYPES[analysis_type],
                "timestamp": datetime.now().isoformat(),
                "context_used": {
                    "has_context": context['has_context'],
                    "sources": context.get('sources', [])
                },
                "result": analysis_result
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Ошибка при анализе: {e}")
            return {
                "success": False,
                "error": str(e),
                "analysis_type": analysis_type
            }
    
    def analyze_with_save(self, transcript: str, analysis_type: str, 
                         output_dir: str = "./rag_analysis",
                         user_query: Optional[str] = None) -> Dict[str, Any]:
        """Анализ с сохранением результата"""
        
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        result = self.analyze(transcript, analysis_type, user_query)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{analysis_type}_analysis_{timestamp}.json"
        filepath = Path(output_dir) / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Результат сохранен в {filepath}")
        print(f"\n✅ Результат сохранен в: {filepath}")
        
        return result