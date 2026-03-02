#!/usr/bin/env python3
"""
Meeting Assistant - локальный ассистент для записи и анализа встреч
"""

import os
import sys
from pathlib import Path
from datetime import datetime

# Добавляем корневую папку проекта в путь Python
current_file = Path(__file__).resolve()
current_dir = current_file.parent  # src/
project_root = current_dir.parent  # meeting_assistant/

if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# Сначала импортируем logger и config
from src.utils.logger import setup_logger
from src.config import (
    RECORDINGS_DIR, TRANSCRIPTS_DIR, PROTOCOLS_DIR, DOCUMENTS_DIR,
    LLM_MODEL, SAMPLE_RATE
)

# Настраиваем логгер сразу после импорта
logger = setup_logger()

# Теперь импортируем остальные модули
try:
    from src.utils.file_utils import select_file, list_files, get_file_size_str
    from src.audio.recorder import record_meeting
    from src.audio.multi_recorder import record_meeting_dual
    from src.processing.transcriber import transcribe_meeting
    from src.processing.analyzer import analyze_meeting
    from src.processing.advanced_analyzer import analyze_transcript_interactive
    print("✅ Основные модули импортированы успешно")
except ImportError as e:
    print(f"❌ Ошибка импорта основных модулей: {e}")
    print(f"   Текущий sys.path: {sys.path}")
    sys.exit(1)

# Проверяем наличие RAG модулей
RAG_AVAILABLE = False
try:
    # Пробуем импортировать RAG модули
    from src.rag.embeddings import EmbeddingsModel
    from src.rag.vector_store import VectorStore
    from src.rag.document_processor import DocumentProcessor
    from src.rag.retriever import SmartRetriever
    from src.rag.index_manager import IndexManager
    from src.rag.rag_analyzer import RAGAnalyzer
    from src.rag.smart_search import SmartSearch
    from src.rag.api_analyzer import APIAnalyzer
    from src.rag_menu import run_rag_menu
    RAG_AVAILABLE = True
    print("✅ RAG модули доступны")
except ImportError as e:
    RAG_AVAILABLE = False
    print(f"ℹ️ RAG модули не установлены (опционально): {e}")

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

def show_menu():
    """Показать меню программы"""
    print_header(f"🎙️ MEETING ASSISTANT v0.2.0")
    
    print(f"\n{Colors.CYAN}📁 Директории проекта:{Colors.RESET}")
    print(f"   Записи:      {RECORDINGS_DIR}")
    print(f"   Расшифровки: {TRANSCRIPTS_DIR}")
    print(f"   Протоколы:   {PROTOCOLS_DIR}")
    print(f"   Документы:   {DOCUMENTS_DIR}")
    
    print(f"\n{Colors.GREEN}🚀 Меню:{Colors.RESET}")
    print(f"   {Colors.BOLD}1.{Colors.RESET} 🎤 Записать встречу (только микрофон)")
    print(f"   {Colors.BOLD}1a.{Colors.RESET} 🎤 Записать встречу (DUAL - микрофон + собеседники)")
    print(f"   {Colors.BOLD}2.{Colors.RESET} 📝 Расшифровать аудио")
    print(f"   {Colors.BOLD}3.{Colors.RESET} 🤖 Создать протокол")
    print(f"   {Colors.BOLD}3a.{Colors.RESET} 🔍 Расширенный анализ транскрипции")
    
    # Показываем пункт RAG только если модули доступны
    if RAG_AVAILABLE:
        print(f"   {Colors.BOLD}4.{Colors.RESET} 📚 RAG система (база знаний)")
    
    print(f"\n   {Colors.BOLD}6.{Colors.RESET} 📋 Показать список записей")
    print(f"   {Colors.BOLD}7.{Colors.RESET} 📋 Показать список расшифровок")
    print(f"   {Colors.BOLD}8.{Colors.RESET} 📋 Показать список протоколов")
    print(f"   {Colors.BOLD}9.{Colors.RESET} 📊 Показать статистику")
    print(f"   {Colors.BOLD}0.{Colors.RESET} 🚪 Выход")
    print(Colors.CYAN + "="*60 + Colors.RESET)

def show_recordings():
    """Показать список записей"""
    recordings = list_files(RECORDINGS_DIR, "*.wav")
    
    if not recordings:
        print_warning("Нет сохраненных записей")
        return None
    
    print_header("СОХРАНЕННЫЕ ЗАПИСИ")
    
    for i, rec in enumerate(recordings[:20], 1):
        size = rec.stat().st_size / (1024 * 1024)
        modified = datetime.fromtimestamp(rec.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
        print(f"   {Colors.GREEN}{i:2}.{Colors.RESET} 🎤 {rec.name} ({size:.1f} МБ, {modified})")
    
    if len(recordings) > 20:
        print(f"\n   {Colors.YELLOW}... и еще {len(recordings) - 20} записей{Colors.RESET}")
    
    return recordings

def show_transcripts():
    """Показать список расшифровок"""
    transcripts = list_files(TRANSCRIPTS_DIR, "*.txt")
    
    if not transcripts:
        print_warning("Нет сохраненных расшифровок")
        return None
    
    print_header("СОХРАНЕННЫЕ РАСШИФРОВКИ")
    
    for i, trans in enumerate(transcripts[:20], 1):
        size = trans.stat().st_size / 1024
        modified = datetime.fromtimestamp(trans.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
        print(f"   {Colors.GREEN}{i:2}.{Colors.RESET} 📝 {trans.name} ({size:.1f} КБ, {modified})")
    
    if len(transcripts) > 20:
        print(f"\n   {Colors.YELLOW}... и еще {len(transcripts) - 20} расшифровок{Colors.RESET}")
    
    return transcripts

def show_protocols():
    """Показать список протоколов"""
    protocols = list_files(PROTOCOLS_DIR, "*.*")
    protocols = [p for p in protocols if p.suffix.lower() in ['.md', '.json']]
    
    if not protocols:
        print_warning("Нет сохраненных протоколов")
        return None
    
    print_header("СОХРАНЕННЫЕ ПРОТОКОЛЫ")
    
    for i, prot in enumerate(protocols[:20], 1):
        size = prot.stat().st_size / 1024
        modified = datetime.fromtimestamp(prot.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
        icon = "📋" if prot.suffix.lower() == '.json' else "📄"
        print(f"   {Colors.GREEN}{i:2}.{Colors.RESET} {icon} {prot.name} ({size:.1f} КБ, {modified})")
    
    if len(protocols) > 20:
        print(f"\n   {Colors.YELLOW}... и еще {len(protocols) - 20} протоколов{Colors.RESET}")
    
    return protocols

def show_statistics():
    """Показывает статистику по проекту"""
    print_header("📊 СТАТИСТИКА ПРОЕКТА")
    
    recordings = list(RECORDINGS_DIR.glob("*.wav"))
    transcripts = list(TRANSCRIPTS_DIR.glob("*.txt"))
    protocols = list(PROTOCOLS_DIR.glob("*.*"))
    protocols = [p for p in protocols if p.suffix.lower() in ['.md', '.json']]
    
    # Размер записей
    recordings_size = sum(f.stat().st_size for f in recordings) / (1024 * 1024)
    transcripts_size = sum(f.stat().st_size for f in transcripts) / 1024
    protocols_size = sum(f.stat().st_size for f in protocols) / 1024
    
    print(f"\n{Colors.CYAN}📁 Общая информация:{Colors.RESET}")
    print(f"   • Всего записей: {len(recordings)} ({recordings_size:.1f} МБ)")
    print(f"   • Всего расшифровок: {len(transcripts)} ({transcripts_size:.1f} КБ)")
    print(f"   • Всего протоколов: {len(protocols)} ({protocols_size:.1f} КБ)")
    
    if RAG_AVAILABLE:
        # Документы в RAG
        docs_count = 0
        for ext in ['*.pdf', '*.json', '*.txt', '*.puml', '*.bpmn']:
            docs_count += len(list(DOCUMENTS_DIR.rglob(ext)))
        print(f"   • Документов в RAG: {docs_count}")
    
    # Последние активности
    all_files = []
    all_files.extend(recordings)
    all_files.extend(transcripts)
    all_files.extend(protocols)
    
    if all_files:
        latest = max(all_files, key=lambda x: x.stat().st_mtime)
        latest_time = datetime.fromtimestamp(latest.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
        print(f"\n{Colors.CYAN}🕐 Последняя активность:{Colors.RESET}")
        print(f"   • {latest.name} ({latest_time})")
    
    input("\nНажмите Enter для продолжения...")

def main():
    """Главная функция"""
    logger.info("Meeting Assistant запущен")
    
    while True:
        show_menu()
        
        try:
            choice = input(f"\n{Colors.YELLOW}Выберите действие: {Colors.RESET}").strip().lower()
            
            # Запись встречи (только микрофон)
            if choice == "1":
                print_info("Запуск записи встречи (только микрофон)...")
                audio_file = record_meeting()
                
                if audio_file:
                    print_success(f"Запись сохранена: {audio_file}")
                    decode_now = input("\n🔄 Расшифровать сейчас? (д/н): ").strip().lower()
                    if decode_now in ['д', 'да', 'y', 'yes', '']:
                        print_info("Запускаем расшифровку...")
                        result, transcript_path = transcribe_meeting(str(audio_file))
                        if transcript_path:
                            print_success(f"Расшифровка сохранена: {transcript_path}")
                else:
                    print_error("Запись не выполнена")
            
            # DUAL-запись
            elif choice == "1a":
                print_info("Запуск DUAL-записи встречи...")
                print("   (микрофон + виртуальный кабель для собеседников)")
                audio_file = record_meeting_dual()
                
                if audio_file:
                    print_success(f"Запись сохранена: {audio_file}")
                    decode_now = input("\n🔄 Расшифровать сейчас? (д/н): ").strip().lower()
                    if decode_now in ['д', 'да', 'y', 'yes', '']:
                        print_info("Запускаем расшифровку...")
                        result, transcript_path = transcribe_meeting(str(audio_file))
                        if transcript_path:
                            print_success(f"Расшифровка сохранена: {transcript_path}")
                else:
                    print_error("Запись не выполнена")
            
            # Расшифровка аудио
            elif choice == "2":
                recordings = show_recordings()
                if recordings:
                    selected = select_file(recordings[:20], "запись")
                    if selected:
                        print_info(f"Расшифровка файла: {selected.name}")
                        result, transcript_path = transcribe_meeting(str(selected))
                        if transcript_path:
                            print_success(f"Расшифровка сохранена: {transcript_path}")
            
            # Создание протокола
            elif choice == "3":
                transcripts = show_transcripts()
                if transcripts:
                    selected = select_file(transcripts[:20], "расшифровку")
                    if selected:
                        print_info(f"Анализ расшифровки: {selected.name}")
                        protocol_data, protocol_file = analyze_meeting(str(selected))
                        if protocol_file:
                            print_success(f"Протокол создан: {protocol_file}")
            
            # Расширенный анализ
            elif choice == "3a":
                transcripts = show_transcripts()
                if transcripts:
                    selected = select_file(transcripts[:20], "расшифровку")
                    if selected:
                        print_info(f"Расширенный анализ: {selected.name}")
                        try:
                            result, output_file = analyze_transcript_interactive(str(selected))
                            if output_file:
                                print_success(f"Анализ сохранен: {output_file}")
                        except Exception as e:
                            print_error(f"Ошибка при анализе: {e}")
            
            # RAG система
            elif choice == "4" and RAG_AVAILABLE:
                print_info("Запуск RAG системы...")
                try:
                    run_rag_menu()
                except Exception as e:
                    print_error(f"Ошибка при запуске RAG системы: {e}")
                    import traceback
                    traceback.print_exc()
            
            # Показать список записей
            elif choice == "6":
                show_recordings()
                input("\nНажмите Enter для продолжения...")
            
            # Показать список расшифровок
            elif choice == "7":
                show_transcripts()
                input("\nНажмите Enter для продолжения...")
            
            # Показать список протоколов
            elif choice == "8":
                show_protocols()
                input("\nНажмите Enter для продолжения...")
            
            # Показать статистику
            elif choice == "9":
                show_statistics()
            
            # Выход
            elif choice == "0":
                print_success("До свидания!")
                break
            
            else:
                if choice == "4" and not RAG_AVAILABLE:
                    print_warning("RAG система не доступна. Установите зависимости.")
                else:
                    print_error("Неверный выбор. Попробуйте снова.")
                
        except KeyboardInterrupt:
            print(f"\n\n{Colors.YELLOW}Программа прервана пользователем{Colors.RESET}")
            break
        except Exception as e:
            logger.error(f"Ошибка: {e}", exc_info=True)
            print_error(f"Произошла ошибка: {e}")
            input("\nНажмите Enter для продолжения...")

if __name__ == "__main__":
    main()