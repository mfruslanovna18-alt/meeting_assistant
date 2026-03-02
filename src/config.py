import os
from pathlib import Path

# Базовые пути
BASE_DIR = Path(__file__).parent.parent
RECORDINGS_DIR = BASE_DIR / "recordings"
TRANSCRIPTS_DIR = BASE_DIR / "transcripts"
PROTOCOLS_DIR = BASE_DIR / "protocols"
LOGS_DIR = BASE_DIR / "logs"

# Добавляем недостающие директории для анализов
ANALYSIS_DIR = PROTOCOLS_DIR / "analysis"  # Для расширенного анализа
DIAGRAMS_DIR = ANALYSIS_DIR / "diagrams"   # Для PlantUML диаграмм

# RAG пути
RAG_DATA_DIR = BASE_DIR / "rag_data"
DOCUMENTS_DIR = BASE_DIR / "documents"
DOCUMENTS_API_DIR = DOCUMENTS_DIR / "api"
DOCUMENTS_CONFLUENCE_DIR = DOCUMENTS_DIR / "confluence"
DOCUMENTS_TRANSCRIPTS_DIR = DOCUMENTS_DIR / "transcripts"
DOCUMENTS_DIAGRAMS_DIR = DOCUMENTS_DIR / "diagrams"
RAG_ANALYSIS_DIR = BASE_DIR / "rag_analysis"

# Создаем папки если их нет
for dir_path in [
    RECORDINGS_DIR, TRANSCRIPTS_DIR, PROTOCOLS_DIR, LOGS_DIR,
    ANALYSIS_DIR, DIAGRAMS_DIR,  # Добавляем новые директории
    RAG_DATA_DIR, DOCUMENTS_DIR, DOCUMENTS_API_DIR, DOCUMENTS_CONFLUENCE_DIR,
    DOCUMENTS_TRANSCRIPTS_DIR, DOCUMENTS_DIAGRAMS_DIR, RAG_ANALYSIS_DIR
]:
    dir_path.mkdir(exist_ok=True)

# Настройки аудио
SAMPLE_RATE = 16000  # Hz
CHANNELS = 1  # Моно
AUDIO_FORMAT = 'wav'

# Настройки Whisper
WHISPER_MODEL_SIZE = "large-v3"
WHISPER_DEVICE = "cpu"  # Для Windows пока cpu
WHISPER_COMPUTE_TYPE = "int8"

# Настройки LLM
LLM_MODEL = "gemma3:27b"
LLM_TEMPERATURE = 0.1

# Настройки RAG
RAG_CONFIG = {
    # Настройки векторного хранилища
    "vector_store": {
        "collection_name": "meeting_assistant",
        "persist_directory": str(RAG_DATA_DIR)
    },
    
    # Настройки эмбеддингов
    "embeddings": {
        "model_name": "paraphrase-multilingual-MiniLM-L12-v2",  # Поддерживает русский
        "batch_size": 32
    },
    
    # Настройки обработки документов
    "document_processor": {
        "chunk_size": 500,  # Размер чанка в символах
        "chunk_overlap": 100  # Перекрытие между чанками
    },
    
    # Настройки поиска
    "retriever": {
        "default_n_results": 5,
        "min_relevance": 0.6,  # Минимальная релевантность (0-1)
        "max_context_length": 4000  # Максимальная длина контекста для LLM
    },
    
    # Типы документов для индексации
    "document_types": {
        "api": [".json"],
        "pdf": [".pdf"],
        "diagram": [".puml", ".bpmn"],
        "text": [".txt", ".md"],
        "transcript": [".txt"]  # Транскрипции встреч
    },
    
    # Директории для автоматической индексации
    "watch_directories": {
        "api": str(DOCUMENTS_API_DIR),
        "confluence": str(DOCUMENTS_CONFLUENCE_DIR),
        "transcripts": str(DOCUMENTS_TRANSCRIPTS_DIR),
        "diagrams": str(DOCUMENTS_DIAGRAMS_DIR)
    }
}

# Типы анализа с RAG контекстом
RAG_ANALYSIS_TYPES = {
    "api": "🔌 API контракты (поиск и модификация существующих API)",
    "requirements": "📋 Функциональные требования (сравнение с существующими)",
    "bpmn": "🔄 BPMN диаграммы (анализ бизнес-процессов)",
    "architecture": "🏗️ Архитектурные решения (ADR и компоненты)",
    "entities": "📊 Сущности и атрибуты (модель данных)",
    "similar": "🔍 Поиск похожих обсуждений (по истории встреч)"
}

# Цвета для консольного вывода (если используется colorama)
COLORS = {
    "HEADER": '\033[95m',
    "OKBLUE": '\033[94m',
    "OKCYAN": '\033[96m',
    "OKGREEN": '\033[92m',
    "WARNING": '\033[93m',
    "FAIL": '\033[91m',
    "ENDC": '\033[0m',
    "BOLD": '\033[1m',
    "UNDERLINE": '\033[4m'
}