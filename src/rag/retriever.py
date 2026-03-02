"""
Модуль для интеллектуального поиска по базе знаний
"""

from typing import List, Dict, Any, Optional
import logging
import re

logger = logging.getLogger(__name__)

class SmartRetriever:
    def __init__(self, vector_store, embeddings_model):
        self.vector_store = vector_store
        self.embeddings_model = embeddings_model
    
    def retrieve_context(self, query: str, n_results: int = 5, 
                         doc_type: Optional[str] = None,
                         min_relevance: float = 0.6) -> str:
        """Получает релевантный контекст с улучшенным ранжированием"""
        
        filter_criteria = {"type": doc_type} if doc_type else None
        
        # Получаем больше результатов для последующей фильтрации
        results = self.vector_store.search_by_text(
            query, 
            self.embeddings_model,
            n_results=n_results * 3,
            filter_criteria=filter_criteria
        )
        
        if not results:
            return "Контекст не найден."
        
        # Улучшенная фильтрация и ранжирование
        filtered = []
        for r in results:
            if r.get('distance'):
                relevance = 1 - r['distance']
                
                # Буст для точных совпадений ключевых слов
                text = r['text'].lower()
                query_words = set(query.lower().split())
                matches = sum(1 for word in query_words if word in text)
                if matches > 0:
                    relevance += 0.1 * matches
                
                if relevance >= min_relevance:
                    r['relevance'] = min(relevance, 1.0)
                    filtered.append(r)
        
        # Сортируем по релевантности
        filtered.sort(key=lambda x: x['relevance'], reverse=True)
        filtered = filtered[:n_results]
        
        if not filtered:
            return "Релевантный контекст не найден."
        
        # Форматируем контекст с акцентом на важные части
        context_parts = []
        for i, r in enumerate(filtered, 1):
            source = r['metadata'].get('filename', 'Неизвестный источник')
            doc_type = r['metadata'].get('type', 'unknown')
            relevance = r.get('relevance', 0)
            
            # Выделяем ключевые предложения
            text = r['text']
            sentences = re.split(r'[.!?]+', text)
            key_sentences = []
            
            for sent in sentences:
                if any(word in sent.lower() for word in query.lower().split()):
                    key_sentences.append(sent.strip())
            
            # Если нашли ключевые предложения, показываем их
            if key_sentences:
                context_parts.append(
                    f"[{i}] {source} ({doc_type}) - релевантность: {relevance:.2%}\n"
                    f"Ключевые фрагменты:\n" + 
                    "\n".join(f"  • {s}" for s in key_sentences[:3]) +
                    f"\n[Полный текст: {len(text)} символов]\n"
                )
            else:
                # Иначе показываем начало текста
                preview = text[:300] + "..." if len(text) > 300 else text
                context_parts.append(
                    f"[{i}] {source} ({doc_type}) - релевантность: {relevance:.2%}\n"
                    f"{preview}\n"
                )
        
        return "\n---\n".join(context_parts)
    
    def retrieve_structured(self, query: str, n_results: int = 5,
                           doc_type: Optional[str] = None) -> List[Dict]:
        """Возвращает структурированные результаты с релевантностью"""
        
        filter_criteria = {"type": doc_type} if doc_type else None
        
        results = self.vector_store.search_by_text(
            query,
            self.embeddings_model,
            n_results=n_results * 2,
            filter_criteria=filter_criteria
        )
        
        # Добавляем оценку релевантности
        for r in results:
            if r.get('distance'):
                r['relevance'] = 1 - r['distance']
                
                # Буст для точных совпадений
                text = r['text'].lower()
                query_words = set(query.lower().split())
                matches = sum(1 for word in query_words if word in text)
                if matches > 0:
                    r['relevance'] += 0.1 * matches
                r['relevance'] = min(r['relevance'], 1.0)
        
        # Сортируем и ограничиваем
        results.sort(key=lambda x: x.get('relevance', 0), reverse=True)
        return results[:n_results]