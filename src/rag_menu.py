"""
Модуль для меню RAG системы
Расположение: /src/rag_menu.py
"""

import os
import sys
import json
import re
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional
import io

# Настройка кодировки для Windows
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Добавляем путь к проекту
sys.path.append(str(Path(__file__).parent.parent))

# Импортируем RAG компоненты
try:
    from src.rag.embeddings import EmbeddingsModel
    from src.rag.vector_store import VectorStore
    from src.rag.document_processor import DocumentProcessor
    from src.rag.retriever import SmartRetriever
    from src.rag.index_manager import IndexManager
    from src.rag.rag_analyzer import RAGAnalyzer
    from src.rag.smart_search import SmartSearch
    from src.rag.api_analyzer import APIAnalyzer
    from src.config import (
        RAG_CONFIG, RAG_ANALYSIS_TYPES,
        DOCUMENTS_DIR, RAG_ANALYSIS_DIR
    )
    from src.utils.logger import setup_logger
    RAG_COMPONENTS_AVAILABLE = True
except ImportError as e:
    RAG_COMPONENTS_AVAILABLE = False
    print(f"⚠️ Некоторые RAG компоненты не доступны: {e}")

# Настройка логирования
logger = setup_logger("rag_menu")

# Цвета для консоли
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'
    
    # Синонимы
    YELLOW = WARNING
    RED = FAIL
    GREEN = OKGREEN
    BLUE = OKBLUE
    CYAN = OKCYAN
    MAGENTA = HEADER
    RESET = ENDC

def print_header(text: str):
    """Печатает заголовок"""
    print(f"\n{Colors.CYAN}{'='*60}")
    print(f"{Colors.GREEN}{text}")
    print(f"{Colors.CYAN}{'='*60}{Colors.RESET}")

def print_success(text: str):
    """Печатает сообщение об успехе"""
    print(f"{Colors.GREEN}✅ {text}{Colors.RESET}")

def print_error(text: str):
    """Печатает сообщение об ошибке"""
    print(f"{Colors.RED}❌ {text}{Colors.RESET}")

def print_info(text: str):
    """Печатает информационное сообщение"""
    print(f"{Colors.BLUE}ℹ️ {text}{Colors.RESET}")

def print_warning(text: str):
    """Печатает предупреждение"""
    print(f"{Colors.YELLOW}⚠️ {text}{Colors.RESET}")

def init_rag_components():
    """
    Инициализирует все компоненты RAG системы
    
    Returns:
        Словарь с компонентами или None в случае ошибки
    """
    if not RAG_COMPONENTS_AVAILABLE:
        print_warning("RAG компоненты не доступны")
        return None
    
    try:
        print_info("Инициализация RAG компонентов...")
        
        # Создаем компоненты
        embeddings = EmbeddingsModel(
            model_name=RAG_CONFIG["embeddings"]["model_name"]
        )
        
        vector_store = VectorStore(
            persist_directory=RAG_CONFIG["vector_store"]["persist_directory"],
            collection_name=RAG_CONFIG["vector_store"]["collection_name"]
        )
        
        processor = DocumentProcessor(
            chunk_size=RAG_CONFIG["document_processor"]["chunk_size"],
            chunk_overlap=RAG_CONFIG["document_processor"]["chunk_overlap"]
        )
        
        retriever = SmartRetriever(vector_store, embeddings)
        
        index_manager = IndexManager(processor, vector_store, embeddings)
        
        analyzer = RAGAnalyzer(retriever)
        
        smart_search = SmartSearch(retriever)
        
        api_analyzer = APIAnalyzer(retriever)
        
        print_success("RAG компоненты инициализированы")
        
        return {
            "embeddings": embeddings,
            "vector_store": vector_store,
            "processor": processor,
            "retriever": retriever,
            "index_manager": index_manager,
            "analyzer": analyzer,
            "smart_search": smart_search,
            "api_analyzer": api_analyzer
        }
        
    except Exception as e:
        print_error(f"Ошибка инициализации RAG: {e}")
        logger.error(f"Ошибка инициализации RAG: {e}", exc_info=True)
        return None

def show_index_stats(components):
    """Показывает статистику базы знаний"""
    print_header("СТАТИСТИКА БАЗЫ ЗНАНИЙ")
    
    try:
        # Статистика из IndexManager
        index_stats = components["index_manager"].get_index_stats()
        
        print(f"\n📊 Общая статистика:")
        print(f"   • Всего проиндексировано файлов: {index_stats['total_files_indexed']}")
        print(f"   • Всего чанков: {index_stats['total_chunks']}")
        
        # Статистика из VectorStore
        vector_stats = components["vector_store"].get_collection_stats()
        if 'total_documents' in vector_stats:
            print(f"   • Документов в векторной базе: {vector_stats['total_documents']}")
        
        # Показываем последние индексации
        if index_stats.get('recent_indexes'):
            print(f"\n🕐 Последние индексации:")
            for entry in index_stats['recent_indexes'][:5]:
                timestamp = datetime.fromisoformat(entry['timestamp']).strftime("%d.%m.%Y %H:%M")
                print(f"   • {timestamp} - {Path(entry['file']).name} ({entry['chunks']} чанков)")
        
    except Exception as e:
        print_error(f"Ошибка при получении статистики: {e}")

def index_documents_menu(components):
    """Меню индексации документов"""
    print_header("ИНДЕКСАЦИЯ ДОКУМЕНТОВ")
    
    print("\nВыберите тип индексации:")
    print("1. 📄 Индексировать один файл")
    print("2. 📁 Индексировать все файлы из папки documents")
    print("3. 📂 Индексировать конкретную папку")
    print("4. 🔄 Переиндексировать все файлы")
    print("0. 🔙 Назад")
    
    choice = input("\nВаш выбор: ").strip()
    
    if choice == "1":
        index_single_file(components)
    elif choice == "2":
        index_all_documents(components)
    elif choice == "3":
        index_specific_folder(components)
    elif choice == "4":
        reindex_all(components)

def index_single_file(components):
    """Индексация одного файла"""
    print_header("ИНДЕКСАЦИЯ ОДНОГО ФАЙЛА")
    
    file_path = input("Введите путь к файлу: ").strip()
    
    if not os.path.exists(file_path):
        print_error(f"Файл не найден: {file_path}")
        return
    
    print_info(f"Индексация файла: {file_path}")
    
    result = components["index_manager"].index_file(file_path)
    
    if result['success']:
        if result.get('status') == 'already_indexed':
            print_info(f"Файл уже был проиндексирован ранее")
        else:
            print_success(f"Файл успешно проиндексирован")
            print(f"   • Чанков создано: {result['chunks']}")
            print(f"   • Тип: {result.get('type', 'unknown')}")
    else:
        print_error(f"Ошибка индексации: {result.get('error', 'Неизвестная ошибка')}")

def index_all_documents(components):
    """Индексация всех документов из папки documents"""
    print_header("ИНДЕКСАЦИЯ ВСЕХ ДОКУМЕНТОВ")
    
    print_info(f"Сканирование папки: {DOCUMENTS_DIR}")
    
    if not DOCUMENTS_DIR.exists():
        print_error(f"Папка не найдена: {DOCUMENTS_DIR}")
        return
    
    # Подтверждение
    print_warning("Это может занять некоторое время при большом количестве файлов")
    confirm = input("Продолжить? (y/n): ").strip().lower()
    
    if confirm != 'y':
        print_info("Индексация отменена")
        return
    
    # Запускаем индексацию
    results = components["index_manager"].index_directory(
        str(DOCUMENTS_DIR),
        recursive=True
    )
    
    # Показываем результаты
    print(f"\n📊 Результаты индексации:")
    print(f"   • Всего найдено файлов: {results['total_files']}")
    print(f"   • Успешно проиндексировано: {results['indexed_files']}")
    print(f"   • Ошибок: {results['failed_files']}")
    print(f"   • Всего чанков: {results['total_chunks']}")

def index_specific_folder(components):
    """Индексация конкретной папки"""
    print_header("ИНДЕКСАЦИЯ ПАПКИ")
    
    folder_path = input("Введите путь к папке: ").strip()
    
    if not os.path.exists(folder_path):
        print_error(f"Папка не найдена: {folder_path}")
        return
    
    results = components["index_manager"].index_directory(folder_path, recursive=True)
    
    print(f"\n📊 Результаты индексации папки {folder_path}:")
    print(f"   • Найдено файлов: {results['total_files']}")
    print(f"   • Проиндексировано: {results['indexed_files']}")
    print(f"   • Чанков создано: {results['total_chunks']}")

def reindex_all(components):
    """Переиндексация всех файлов"""
    print_header("ПЕРЕИНДЕКСАЦИЯ ВСЕХ ФАЙЛОВ")
    
    print_warning("Это удалит текущий индекс и создаст новый!")
    print_warning("Все файлы будут проиндексированы заново")
    
    confirm = input("Вы уверены? (y/n): ").strip().lower()
    
    if confirm != 'y':
        print_info("Операция отменена")
        return
    
    # Очищаем индекс
    print_info("Очистка текущего индекса...")
    components["index_manager"].clear_index()
    
    # Индексируем заново
    print_info("Начало переиндексации...")
    index_all_documents(components)

def simple_search(components, query, doc_type):
    """Простой поиск с выводом фрагментов"""
    print_info(f"Поиск: '{query}'...")
    
    results = components["retriever"].retrieve_structured(
        query,
        n_results=10,
        doc_type=doc_type
    )
    
    if not results:
        print_warning("Ничего не найдено")
        return
    
    print_header(f"Найдено {len(results)} результатов")
    
    for i, result in enumerate(results, 1):
        metadata = result['metadata']
        filename = metadata.get('filename', metadata.get('source', 'Unknown'))
        if isinstance(filename, Path):
            filename = filename.name
        doc_type = metadata.get('type', 'unknown')
        relevance = result.get('relevance', 0)
        
        print(f"\n{Colors.GREEN}--- Результат {i} ---{Colors.RESET}")
        print(f"📄 Файл: {filename}")
        print(f"📁 Тип: {doc_type}")
        print(f"📊 Релевантность: {relevance:.2%}")
        
        # Показываем превью текста
        text = result['text']
        preview = text[:300] + "..." if len(text) > 300 else text
        print(f"\n{Colors.CYAN}Содержание:{Colors.RESET}")
        print(preview)
        print(f"\n{Colors.YELLOW}{'-'*50}{Colors.RESET}")

def smart_search(components, query, doc_type):
    """Умный поиск с анализом результатов"""
    print_info("Анализирую документы...")
    
    try:
        smart = components["smart_search"]
        result = smart.search_and_analyze(query, doc_type)
        
        if result["success"]:
            print_header("РЕЗУЛЬТАТ ПОИСКА")
            print(f"\n{Colors.CYAN}Ответ:{Colors.RESET}")
            print(result["answer"])
            
            if result.get("sources"):
                print(f"\n{Colors.YELLOW}Источники:{Colors.RESET}")
                for source in result["sources"]:
                    print(f"  📄 {source['file']} (релевантность: {source['relevance']:.2%})")
        else:
            print_error(result.get("error", "Ошибка при поиске"))
            
    except Exception as e:
        print_error(f"Ошибка при умном поиске: {e}")

def comprehensive_api_analysis(components, api_name):
    """Комплексный анализ API с полным отображением информации"""
    print_info(f"Выполняю комплексный анализ API: {api_name}...")
    
    try:
        api_analyzer = components["api_analyzer"]
        analysis = api_analyzer.analyze_api(api_name)
        
        if analysis["success"]:
            print_header(f"КОМПЛЕКСНЫЙ АНАЛИЗ API: {api_name}")
            
            # Статус коды
            status = analysis["status_codes"]
            if status["all"]:
                print(f"\n{Colors.CYAN}📊 СТАТУС КОДЫ:{Colors.RESET}")
                
                # Группируем по типам
                success_codes = [c for c in status["all"] if c['code'].startswith('2')]
                client_error_codes = [c for c in status["all"] if c['code'].startswith('4')]
                server_error_codes = [c for c in status["all"] if c['code'].startswith('5')]
                other_codes = [c for c in status["all"] if not (c['code'].startswith('2') or c['code'].startswith('4') or c['code'].startswith('5'))]
                
                if success_codes:
                    print(f"\n   {Colors.GREEN}✅ Успешные ответы (2xx):{Colors.RESET}")
                    for code in success_codes:
                        desc = f" - {code['description']}" if code['description'] else ""
                        print(f"      • {code['code']}{desc}")
                
                if client_error_codes:
                    print(f"\n   {Colors.RED}❌ Ошибки клиента (4xx):{Colors.RESET}")
                    for code in client_error_codes:
                        desc = f" - {code['description']}" if code['description'] else ""
                        print(f"      • {code['code']}{desc}")
                
                if server_error_codes:
                    print(f"\n   {Colors.YELLOW}⚠️ Ошибки сервера (5xx):{Colors.RESET}")
                    for code in server_error_codes:
                        desc = f" - {code['description']}" if code['description'] else ""
                        print(f"      • {code['code']}{desc}")
                
                if other_codes:
                    print(f"\n   {Colors.BLUE}📝 Другие статусы:{Colors.RESET}")
                    for code in other_codes:
                        desc = f" - {code['description']}" if code['description'] else ""
                        print(f"      • {code['code']}{desc}")
                
                print(f"\n   {Colors.CYAN}📊 Всего найдено статус кодов: {len(status['all'])}{Colors.RESET}")
            else:
                print(f"\n{Colors.YELLOW}   Статус коды не найдены{Colors.RESET}")
            
            # Эндпоинты
            endpoints = analysis["endpoints"]
            if endpoints["all"]:
                print(f"\n{Colors.CYAN}🔌 ЭНДПОИНТЫ:{Colors.RESET}")
                
                # Группируем по методам для статистики
                method_counts = {"GET": 0, "POST": 0, "PUT": 0, "DELETE": 0, "PATCH": 0}
                
                for endpoint in endpoints["all"]:
                    method = endpoint['method'].upper()
                    if method in method_counts:
                        method_counts[method] += 1
                    
                    # Цвет для метода
                    if method == 'GET':
                        method_color = Colors.GREEN
                    elif method == 'POST':
                        method_color = Colors.BLUE
                    elif method in ['PUT', 'PATCH']:
                        method_color = Colors.YELLOW
                    elif method == 'DELETE':
                        method_color = Colors.RED
                    else:
                        method_color = ''
                    
                    print(f"\n   {method_color}{method:6}{Colors.RESET} {endpoint['path']}")
                    if endpoint.get('description'):
                        print(f"      {endpoint['description']}")
                
                # Статистика по методам
                stats = []
                for method, count in method_counts.items():
                    if count > 0:
                        stats.append(f"{method}: {count}")
                
                print(f"\n   {Colors.CYAN}📊 Всего эндпоинтов: {endpoints['count']}{Colors.RESET}")
                if stats:
                    print(f"      По методам: {', '.join(stats)}")
            else:
                print(f"\n{Colors.YELLOW}   Эндпоинты не найдены{Colors.RESET}")
            
            # Схемы данных
            schemas = analysis["schemas"]
            if schemas["all"]:
                print(f"\n{Colors.CYAN}📋 СХЕМЫ ДАННЫХ:{Colors.RESET}")
                for schema in schemas["all"]:
                    print(f"\n   • {schema['name']}")
                    if schema.get('properties'):
                        props = ', '.join(schema['properties'][:5])
                        if schema['properties']:
                            print(f"      Поля: {props}{'...' if len(schema['properties']) > 5 else ''}")
                
                print(f"\n   {Colors.CYAN}📊 Всего схем: {schemas['count']}{Colors.RESET}")
            else:
                print(f"\n{Colors.YELLOW}   Схемы данных не найдены{Colors.RESET}")
            
            # Источники
            if analysis.get("sources"):
                print(f"\n{Colors.YELLOW}Источники:{Colors.RESET}")
                for source in analysis["sources"]:
                    print(f"  📄 {source}")
            
        else:
            print_error(analysis.get("error", f"API {api_name} не найден"))
            
    except Exception as e:
        print_error(f"Ошибка при анализе API: {e}")
        import traceback
        traceback.print_exc()

def answer_api_question(components, api_name, question):
    """Отвечает на вопрос по API с помощью LLM"""
    print_info(f"Анализирую вопрос с помощью LLM...")
    
    try:
        # Получаем все данные по API
        results = components["retriever"].retrieve_structured(
            api_name,
            n_results=30,
            doc_type="api"
        )
        
        if not results:
            print_warning(f"API {api_name} не найден")
            return
        
        # Собираем полный текст документа
        full_text = ""
        sources = set()
        for result in results:
            full_text += result['text'] + "\n"
            sources.add(result['metadata'].get('filename', 'Unknown'))
        
        # Формируем промпт для LLM
        prompt = f"""
        Ты - эксперт по анализу API документации. Ответь на вопрос пользователя, 
        используя информацию из предоставленной документации API.
        
        НАЗВАНИЕ API: {api_name}
        
        ДОКУМЕНТАЦИЯ API:
        {full_text[:8000]}
        
        ВОПРОС ПОЛЬЗОВАТЕЛЯ: {question}
        
        Твоя задача:
        1. Внимательно изучи документацию API
        2. Найди точный ответ на вопрос пользователя
        3. Если информация отсутствует, четко скажи об этом
        4. Дай структурированный и понятный ответ
        
        ТВОЙ ОТВЕТ:
        """
        
        # Вызываем LLM
        import ollama
        response = ollama.generate(
            model="gemma3:27b",
            prompt=prompt,
            options={
                "temperature": 0.1,
                "top_p": 0.9,
                "num_predict": 2048
            }
        )
        
        answer = response['response'].strip()
        
        # Выводим ответ
        print_header(f"ОТВЕТ НА ВОПРОС: {question}")
        print(f"\n{Colors.CYAN}{answer}{Colors.RESET}")
        
        # Показываем источники
        if sources:
            print(f"\n{Colors.YELLOW}Источники:{Colors.RESET}")
            for source in sources:
                print(f"  📄 {source}")
        
    except Exception as e:
        print_error(f"Ошибка при обработке вопроса: {e}")

def search_menu(components):
    """Полноценное меню поиска по базе знаний"""
    print_header("ПОИСК ПО БАЗЕ ЗНАНИЙ")
    
    print("\nРежим поиска:")
    print("1. 🔍 Простой поиск (показать фрагменты)")
    print("2. 🤖 Умный поиск (проанализировать и ответить)")
    print("3. 🔌 Анализ API документации")
    print("4. 🧠 Задать вопрос по API")
    print("0. 🔙 Назад")
    
    mode = input("\nВыберите режим (1-4): ").strip()
    
    if mode == "0":
        return
    
    # Режимы для работы с API (3 и 4)
    if mode in ["3", "4"]:
        print(f"\n{Colors.CYAN}Введите название API (например: user_service){Colors.RESET}")
        api_name = input("Название API: ").strip()
        
        if not api_name:
            print_warning("Название API не может быть пустым")
            return
        
        if mode == "3":
            comprehensive_api_analysis(components, api_name)
        elif mode == "4":
            print(f"\n{Colors.CYAN}Задайте вопрос по API {api_name}{Colors.RESET}")
            question = input("Вопрос: ").strip()
            if not question:
                print_warning("Вопрос не может быть пустым")
                return
            answer_api_question(components, api_name, question)
        return
    
    # Режимы общего поиска (1 и 2)
    query = input("\nВведите поисковый запрос: ").strip()
    if not query:
        print_warning("Запрос не может быть пустым")
        return
    
    print("\nТип документов:")
    print("1. 🌐 Все типы")
    print("2. 🔌 Только API")
    print("3. 📋 Только требования")
    print("4. 🔄 Только диаграммы")
    
    type_choice = input("Выберите тип (1-4): ").strip()
    
    doc_type_map = {
        "1": None,
        "2": "api",
        "3": "pdf",
        "4": "diagram"
    }
    
    doc_type = doc_type_map.get(type_choice)
    
    if mode == "1":
        simple_search(components, query, doc_type)
    elif mode == "2":
        smart_search(components, query, doc_type)

def rag_analysis_menu(components):
    """Меню анализа с RAG контекстом"""
    print_header("АНАЛИЗ С RAG КОНТЕКСТОМ")
    
    # Путь к транскрипциям
    transcripts_dir = Path("./transcripts")
    if not transcripts_dir.exists():
        print_error("Папка с транскрипциями не найдена")
        return
    
    transcripts = list(transcripts_dir.glob("*.txt"))
    
    if not transcripts:
        print_warning("Нет доступных транскрипций")
        return
    
    print("\n📝 Доступные транскрипции:")
    for i, trans in enumerate(transcripts, 1):
        size = trans.stat().st_size / 1024
        modified = datetime.fromtimestamp(trans.stat().st_mtime).strftime("%d.%m.%Y %H:%M")
        print(f"   {i}. {trans.name} ({size:.1f} KB, {modified})")
    
    try:
        choice = int(input("\nВыберите номер транскрипции: ").strip())
        if choice < 1 or choice > len(transcripts):
            print_error("Неверный номер")
            return
        
        transcript_file = transcripts[choice - 1]
        
        # Читаем транскрипцию
        with open(transcript_file, 'r', encoding='utf-8') as f:
            transcript = f.read()
        
        # Выбор типа анализа
        print("\nТип анализа:")
        print("1. 📋 Функциональные требования")
        print("2. 🔧 Нефункциональные требования")
        print("3. 📖 User Stories")
        print("4. 🔄 BPMN диаграмма")
        print("5. 🔌 API контракты")
        print("6. 🏗️ Архитектурные решения")
        print("7. 📊 Сущности и атрибуты")
        print("8. ⚠️ Риски и ограничения")
        
        analysis_type = input("\nВыберите тип анализа (1-8): ").strip()
        
        # Маппинг типов анализа
        analysis_prompts = {
            "1": "Извлеки функциональные требования из встречи. Верни результат в формате JSON.",
            "2": "Извлеки нефункциональные требования из встречи. Верни результат в формате JSON.",
            "3": "Создай User Stories на основе встречи. Верни результат в формате JSON.",
            "4": "Опиши бизнес-процесс в формате BPMN. Верни результат в формате JSON с полем plantuml_code.",
            "5": "Опиши API контракты на основе встречи. Верни результат в формате JSON.",
            "6": "Извлеки архитектурные решения из встречи. Верни результат в формате JSON.",
            "7": "Извлеки сущности данных из встречи. Верни результат в формате JSON.",
            "8": "Извлеки риски и ограничения из встречи. Верни результат в формате JSON."
        }
        
        if analysis_type not in analysis_prompts:
            print_error("Неверный тип анализа")
            return
        
        # Формируем промпт для анализа
        prompt = f"""
        {analysis_prompts[analysis_type]}
        
        ТРАНСКРИПЦИЯ ВСТРЕЧИ:
        {transcript}
        
        Используй только информацию из транскрипции.
        Ответ должен быть в формате JSON.
        
        ТВОЙ ОТВЕТ:
        """
        
        print_info("Выполняю анализ...")
        
        # Вызываем LLM
        import ollama
        response = ollama.generate(
            model="gemma3:27b",
            prompt=prompt,
            options={
                "temperature": 0.1,
                "top_p": 0.9,
                "num_predict": 4096
            }
        )
        
        result_text = response['response']
        
        # Пытаемся извлечь JSON
        try:
            start_idx = result_text.find('{')
            end_idx = result_text.rfind('}') + 1
            if start_idx >= 0 and end_idx > start_idx:
                result = json.loads(result_text[start_idx:end_idx])
            else:
                result = {"analysis": result_text}
        except:
            result = {"analysis": result_text}
        
        # Сохраняем результат
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"analysis_{timestamp}.json"
        filepath = RAG_ANALYSIS_DIR / filename
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        print_success(f"Анализ сохранен в {filepath}")
        
        # Показываем результат
        print(f"\n{Colors.CYAN}Результат:{Colors.RESET}")
        result_str = json.dumps(result, indent=2, ensure_ascii=False)
        print(result_str[:1000] + "..." if len(result_str) > 1000 else result_str)
        
        # Если это BPMN диаграмма, сохраняем отдельно
        if analysis_type == "4" and "plantuml_code" in result:
            diagrams_dir = Path("./diagrams")
            diagrams_dir.mkdir(exist_ok=True)
            diagram_file = diagrams_dir / f"diagram_{timestamp}.puml"
            with open(diagram_file, 'w', encoding='utf-8') as f:
                f.write(result["plantuml_code"])
            print_success(f"Диаграмма сохранена в {diagram_file}")
        
    except ValueError:
        print_error("Введите число")
    except Exception as e:
        print_error(f"Ошибка: {e}")
        import traceback
        traceback.print_exc()

def manage_index_menu(components):
    """Меню управления индексом"""
    print_header("УПРАВЛЕНИЕ ИНДЕКСОМ")
    
    print("\n1. 📋 Показать проиндексированные файлы")
    print("2. 🗑️ Удалить файл из индекса")
    print("3. 🧹 Очистить весь индекс")
    print("0. 🔙 Назад")
    
    choice = input("\nВаш выбор: ").strip()
    
    if choice == "1":
        show_indexed_files(components)
    elif choice == "2":
        remove_from_index(components)
    elif choice == "3":
        clear_index(components)

def show_indexed_files(components):
    """Показывает список проиндексированных файлов"""
    print_header("ПРОИНДЕКСИРОВАННЫЕ ФАЙЛЫ")
    
    indexed_files = components["index_manager"].get_indexed_files()
    
    if not indexed_files:
        print_warning("Нет проиндексированных файлов")
        return
    
    print(f"\nВсего файлов: {len(indexed_files)}\n")
    
    # Группируем по типу
    by_type = {}
    for entry in indexed_files:
        f_type = entry.get('type', 'unknown')
        if f_type not in by_type:
            by_type[f_type] = []
        by_type[f_type].append(entry)
    
    for f_type, files in by_type.items():
        print(f"\n{Colors.CYAN}{f_type.upper()}:{Colors.RESET}")
        for entry in files:
            timestamp = datetime.fromisoformat(entry['timestamp']).strftime("%d.%m.%Y %H:%M")
            filename = Path(entry['file']).name
            print(f"   📄 {filename}")
            print(f"      📅 {timestamp} | 📊 {entry['chunks']} чанков")

def remove_from_index(components):
    """Удаляет файл из индекса"""
    print_header("УДАЛЕНИЕ ИЗ ИНДЕКСА")
    
    file_path = input("Введите путь к файлу для удаления: ").strip()
    
    if components["index_manager"].remove_from_index(file_path):
        print_success(f"Файл удален из индекса: {file_path}")
    else:
        print_error(f"Не удалось удалить файл")

def clear_index(components):
    """Очищает весь индекс"""
    print_header("ОЧИСТКА ИНДЕКСА")
    
    print_warning("Это удалит все проиндексированные документы!")
    confirm = input("Вы уверены? (y/n): ").strip().lower()
    
    if confirm == 'y':
        if components["index_manager"].clear_index():
            print_success("Индекс очищен")
        else:
            print_error("Ошибка при очистке индекса")

def show_document_directories():
    """Показывает доступные директории для индексации"""
    print_header("ДОСТУПНЫЕ ДИРЕКТОРИИ ДЛЯ ИНДЕКСАЦИИ")
    
    dirs = [
        ("🔌 API контракты", Path("./documents/api")),
        ("📋 Confluence PDF", Path("./documents/confluence")),
        ("📝 Транскрипции", Path("./documents/transcripts")),
        ("🔄 Диаграммы", Path("./documents/diagrams"))
    ]
    
    for name, path in dirs:
        if path.exists():
            files = list(path.glob("*"))
            print(f"\n{Colors.CYAN}{name}:{Colors.RESET}")
            print(f"   📁 {path}")
            print(f"   📊 Файлов: {len(files)}")
            
            if files:
                print("   📄 Примеры:")
                for f in files[:3]:
                    size = f.stat().st_size / 1024
                    modified = datetime.fromtimestamp(f.stat().st_mtime).strftime("%d.%m.%Y")
                    print(f"      • {f.name} ({size:.1f} KB, {modified})")
        else:
            print(f"\n{Colors.YELLOW}{name}:{Colors.RESET}")
            print(f"   📁 {path} (папка не создана)")

def run_rag_menu():
    """
    Главная функция меню RAG системы
    """
    # Пытаемся инициализировать компоненты
    components = init_rag_components()
    
    while True:
        print_header("RAG СИСТЕМА - БАЗА ЗНАНИЙ")
        
        print("\n1. 📊 Статистика базы знаний")
        print("2. 📄 Индексация документов")
        print("3. 🔍 Поиск по базе знаний")
        print("4. 🤖 Анализ с RAG контекстом")
        print("5. 🗄️ Управление индексом")
        print("6. 📁 Показать доступные директории")
        print("0. 🔙 Вернуться в главное меню")
        
        choice = input("\nВыберите опцию: ").strip()
        
        if choice == "0":
            break
        elif choice == "1":
            if components:
                show_index_stats(components)
            else:
                print_warning("RAG компоненты не инициализированы")
        elif choice == "2":
            if components:
                index_documents_menu(components)
            else:
                print_warning("RAG компоненты не инициализированы")
        elif choice == "3":
            if components:
                search_menu(components)
            else:
                print_warning("RAG компоненты не инициализированы")
        elif choice == "4":
            if components:
                rag_analysis_menu(components)
            else:
                print_warning("RAG компоненты не инициализированы")
        elif choice == "5":
            if components:
                manage_index_menu(components)
            else:
                print_warning("RAG компоненты не инициализированы")
        elif choice == "6":
            show_document_directories()
        else:
            print_error("Неверный выбор")
        
        input("\nНажмите Enter для продолжения...")

if __name__ == "__main__":
    run_rag_menu()