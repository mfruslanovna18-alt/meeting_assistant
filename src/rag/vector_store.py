"""
Модуль для работы с векторным хранилищем ChromaDB
Расположение: /src/rag/vector_store.py
"""

import chromadb
from chromadb.config import Settings
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging
import os

logger = logging.getLogger(__name__)

class VectorStore:
    def __init__(self, persist_directory: str = "./rag_data", collection_name: str = "meeting_assistant"):
        self.persist_directory = persist_directory
        self.collection_name = collection_name
        os.makedirs(persist_directory, exist_ok=True)
        
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(anonymized_telemetry=False)
        )
        self.collection = self._get_or_create_collection(collection_name)
    
    def _get_or_create_collection(self, collection_name: str):
        """Получает или создает коллекцию"""
        try:
            return self.client.get_collection(name=collection_name)
        except:
            return self.client.create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"}
            )
    
    def add_documents(self, chunks: List[Dict[str, Any]], embeddings: List[List[float]]) -> int:
        """
        Добавляет документы в векторное хранилище
        
        Args:
            chunks: Список словарей с полями 'text' и 'metadata'
            embeddings: Список эмбеддингов
        
        Returns:
            Количество добавленных документов
        """
        if not chunks or not embeddings:
            return 0
            
        ids = [f"{i}_{datetime.now().timestamp()}" for i in range(len(chunks))]
        documents = [chunk['text'] for chunk in chunks]
        metadatas = [chunk['metadata'] for chunk in chunks]
        
        try:
            self.collection.add(
                ids=ids, 
                documents=documents, 
                embeddings=embeddings, 
                metadatas=metadatas
            )
            logger.info(f"Added {len(ids)} documents to collection")
            return len(ids)
        except Exception as e:
            logger.error(f"Error adding documents: {e}")
            return 0
    
    def search(self, query_embedding: List[float], n_results: int = 5,
               filter_criteria: Optional[Dict] = None) -> List[Dict]:
        """
        Поиск по векторному эмбеддингу
        
        Args:
            query_embedding: Эмбеддинг запроса
            n_results: Количество результатов
            filter_criteria: Критерии фильтрации в формате ChromaDB where
        
        Returns:
            Список результатов
        """
        try:
            # Преобразуем фильтр в формат ChromaDB
            where_filter = self._prepare_filter(filter_criteria)
            
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=where_filter
            )
            
            formatted = self._format_results(results)
            return formatted
            
        except Exception as e:
            logger.error(f"Search error: {e}")
            return []
    
    def search_by_text(self, query_text: str, embeddings_model, n_results: int = 5,
                      filter_criteria: Optional[Dict] = None) -> List[Dict]:
        """
        Поиск по текстовому запросу
        
        Args:
            query_text: Текстовый запрос
            embeddings_model: Модель эмбеддингов
            n_results: Количество результатов
            filter_criteria: Критерии фильтрации
        
        Returns:
            Список результатов
        """
        try:
            query_embedding = embeddings_model.embed(query_text)
            return self.search(query_embedding, n_results, filter_criteria)
        except Exception as e:
            logger.error(f"Search by text error: {e}")
            return []
    
    def _prepare_filter(self, filter_criteria: Optional[Dict]) -> Optional[Dict]:
        """
        Подготавливает фильтр для ChromaDB
        
        ChromaDB ожидает фильтр в формате:
        - Простой фильтр: {"field": "value"}
        - Сложный фильтр: {"$and": [{"field1": "value1"}, {"field2": "value2"}]}
        
        Args:
            filter_criteria: Исходный словарь фильтрации
        
        Returns:
            Фильтр в формате ChromaDB
        """
        if not filter_criteria:
            return None
        
        # Если фильтр уже в правильном формате (с $and, $or), возвращаем как есть
        if any(key.startswith('$') for key in filter_criteria.keys()):
            return filter_criteria
        
        # Если фильтр содержит несколько условий, оборачиваем в $and
        if len(filter_criteria) > 1:
            and_conditions = []
            for key, value in filter_criteria.items():
                and_conditions.append({key: value})
            return {"$and": and_conditions}
        
        # Если только одно условие, возвращаем как есть
        return filter_criteria
    
    def _format_results(self, results: Dict) -> List[Dict]:
        """
        Форматирует результаты поиска из ChromaDB
        
        Args:
            results: Результаты от ChromaDB
        
        Returns:
            Отформатированный список результатов
        """
        formatted = []
        
        if not results or not results.get('ids'):
            return formatted
        
        # ChromaDB возвращает списки списков
        ids_list = results['ids'][0] if results['ids'] else []
        documents_list = results['documents'][0] if results.get('documents') else []
        metadatas_list = results['metadatas'][0] if results.get('metadatas') else []
        distances_list = results['distances'][0] if results.get('distances') else []
        
        for i in range(len(ids_list)):
            result = {
                'id': ids_list[i],
                'text': documents_list[i] if i < len(documents_list) else '',
                'metadata': metadatas_list[i] if i < len(metadatas_list) else {},
            }
            
            if i < len(distances_list):
                result['distance'] = distances_list[i]
            
            formatted.append(result)
        
        return formatted
    
    def delete_documents(self, filter_criteria: Optional[Dict] = None) -> bool:
        """
        Удаляет документы по фильтру
        
        Args:
            filter_criteria: Критерии фильтрации
        
        Returns:
            True если успешно, False если ошибка
        """
        try:
            where_filter = self._prepare_filter(filter_criteria)
            self.collection.delete(where=where_filter)
            logger.info(f"Deleted documents with filter: {filter_criteria}")
            return True
        except Exception as e:
            logger.error(f"Error deleting documents: {e}")
            return False
    
    def get_collection_stats(self, filter_criteria: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Получает статистику коллекции
        
        Args:
            filter_criteria: Критерии фильтрации
        
        Returns:
            Словарь со статистикой
        """
        try:
            count = self.collection.count()
            
            # Пытаемся получить несколько документов для примера
            sample = None
            if count > 0:
                results = self.collection.query(
                    query_embeddings=[[0.0] * 384],  # Заглушка для эмбеддинга
                    n_results=min(5, count)
                )
                sample = self._format_results(results)
            
            return {
                'total_documents': count,
                'collection_name': self.collection_name,
                'sample_documents': sample
            }
        except Exception as e:
            logger.error(f"Error getting collection stats: {e}")
            return {'total_documents': 0, 'error': str(e)}
    
    def clear_collection(self) -> bool:
        """
        Очищает всю коллекцию
        
        Returns:
            True если успешно, False если ошибка
        """
        try:
            # Удаляем все документы
            self.collection.delete(where={})
            
            # Пересоздаем коллекцию для очистки
            self.client.delete_collection(self.collection_name)
            self.collection = self._get_or_create_collection(self.collection_name)
            
            logger.info("Collection cleared successfully")
            return True
        except Exception as e:
            logger.error(f"Error clearing collection: {e}")
            return False