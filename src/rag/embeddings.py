"""
Модуль для работы с эмбеддингами текста
"""

from sentence_transformers import SentenceTransformer
from typing import List, Union
import logging
import numpy as np

logger = logging.getLogger(__name__)

class EmbeddingsModel:
    def __init__(self, model_name: str = "paraphrase-multilingual-MiniLM-L12-v2"):
        logger.info(f"Загрузка модели эмбеддингов: {model_name}")
        self.model = SentenceTransformer(model_name)
        logger.info("Модель эмбеддингов загружена")
    
    def embed(self, text: Union[str, List[str]]) -> List[float]:
        """
        Создание эмбеддинга для текста
        Возвращает список float для одного текста
        """
        if isinstance(text, str):
            text = [text]
        
        embeddings = self.model.encode(text, normalize_embeddings=True)
        # Убеждаемся, что возвращаем список float, а не вложенный список
        if len(embeddings) == 1:
            return embeddings[0].tolist()
        return embeddings.tolist()
    
    def embed_batch(self, texts: List[str], batch_size: int = 32) -> List[List[float]]:
        """
        Создание эмбеддингов для списка текстов
        Возвращает список списков float
        """
        embeddings = self.model.encode(
            texts, 
            batch_size=batch_size, 
            normalize_embeddings=True,
            show_progress_bar=True
        )
        return embeddings.tolist()