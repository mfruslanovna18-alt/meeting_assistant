@echo off
echo Создание файлов проекта...

:: requirements.txt
echo # Аудио захват и обработка> requirements.txt
echo sounddevice^>=0.4.6>> requirements.txt
echo numpy^>=1.24.0>> requirements.txt
echo scipy^>=1.10.0>> requirements.txt
echo.>> requirements.txt
echo # Speech-to-Text>> requirements.txt
echo faster-whisper^>=0.9.0>> requirements.txt
echo.>> requirements.txt
echo # LLM и анализ>> requirements.txt
echo langchain-ollama^>=0.1.0>> requirements.txt
echo langchain-core^>=0.1.0>> requirements.txt
echo.>> requirements.txt
echo # Утилиты>> requirements.txt
echo python-dotenv^>=1.0.0>> requirements.txt
echo colorama^>=0.4.6>> requirements.txt
echo tqdm^>=4.66.0>> requirements.txt
echo pydub^>=0.25.1>> requirements.txt

:: src\__init__.py
echo # Пакет meeting_assistant > src\__init__.py

:: src\config.py
echo import os > src\config.py
echo from pathlib import Path >> src\config.py
echo. >> src\config.py
echo # Базовые пути >> src\config.py
echo BASE_DIR = Path(__file__).parent.parent >> src\config.py
echo RECORDINGS_DIR = BASE_DIR / "recordings" >> src\config.py
echo TRANSCRIPTS_DIR = BASE_DIR / "transcripts" >> src\config.py
echo PROTOCOLS_DIR = BASE_DIR / "protocols" >> src\config.py
echo LOGS_DIR = BASE_DIR / "logs" >> src\config.py
echo. >> src\config.py
echo # Создаем папки если их нет >> src\config.py
echo for dir_path in [RECORDINGS_DIR, TRANSCRIPTS_DIR, PROTOCOLS_DIR, LOGS_DIR]: >> src\config.py
echo     dir_path.mkdir(exist_ok=True) >> src\config.py
echo. >> src\config.py
echo # Настройки аудио >> src\config.py
echo SAMPLE_RATE = 16000  # Hz >> src\config.py
echo CHANNELS = 1  # Моно >> src\config.py
echo AUDIO_FORMAT = 'wav' >> src\config.py
echo. >> src\config.py
echo # Настройки Whisper >> src\config.py
echo WHISPER_MODEL_SIZE = "large-v3" >> src\config.py
echo WHISPER_DEVICE = "cpu"  # Для Windows пока cpu >> src\config.py
echo WHISPER_COMPUTE_TYPE = "int8" >> src\config.py
echo. >> src\config.py
echo # Настройки LLM >> src\config.py
echo LLM_MODEL = "gemma3:27b" >> src\config.py
echo LLM_TEMPERATURE = 0.1 >> src\config.py

:: src\utils\logger.py
echo import logging > src\utils\logger.py
echo import sys >> src\utils\logger.py
echo from pathlib import Path >> src\utils\logger.py
echo from datetime import datetime >> src\utils\logger.py
echo. >> src\utils\logger.py
echo from src.config import LOGS_DIR >> src\utils\logger.py
echo. >> src\utils\logger.py
echo def setup_logger(name="meeting_assistant"): >> src\utils\logger.py
echo     logger = logging.getLogger(name) >> src\utils\logger.py
echo     logger.setLevel(logging.DEBUG) >> src\utils\logger.py
echo. >> src\utils\logger.py
echo     formatter = logging.Formatter( >> src\utils\logger.py
echo         '%%(asctime)s - %%(name)s - %%(levelname)s - %%(message)s', >> src\utils\logger.py
echo         datefmt='%%Y-%%m-%%d %%H:%%M:%%S' >> src\utils\logger.py
echo     ) >> src\utils\logger.py
echo. >> src\utils\logger.py
echo     log_file = LOGS_DIR / f"meeting_{datetime.now().strftime('%%Y%%m%%d')}.log" >> src\utils\logger.py
echo     file_handler = logging.FileHandler(log_file, encoding='utf-8') >> src\utils\logger.py
echo     file_handler.setLevel(logging.DEBUG) >> src\utils\logger.py
echo     file_handler.setFormatter(formatter) >> src\utils\logger.py
echo. >> src\utils\logger.py
echo     console_handler = logging.StreamHandler(sys.stdout) >> src\utils\logger.py
echo     console_handler.setLevel(logging.INFO) >> src\utils\logger.py
echo     console_handler.setFormatter(formatter) >> src\utils\logger.py
echo. >> src\utils\logger.py
echo     logger.addHandler(file_handler) >> src\utils\logger.py
echo     logger.addHandler(console_handler) >> src\utils\logger.py
echo     return logger >> src\utils\logger.py

:: src\main.py
echo #!/usr/bin/env python3 > src\main.py
echo import sys >> src\main.py
echo from pathlib import Path >> src\main.py
echo. >> src\main.py
echo sys.path.append(str(Path(__file__).parent.parent)) >> src\main.py
echo. >> src\main.py
echo from src.config import RECORDINGS_DIR, TRANSCRIPTS_DIR, PROTOCOLS_DIR >> src\main.py
echo from src.utils.logger import setup_logger >> src\main.py
echo. >> src\main.py
echo logger = setup_logger() >> src\main.py
echo. >> src\main.py
echo def main(): >> src\main.py
echo     print("\n" + "="*60) >> src\main.py
echo     print("🎙️  MEETING ASSISTANT v0.1.0") >> src\main.py
echo     print("="*60) >> src\main.py
echo     print("\n📁 Директории проекта:") >> src\main.py
echo     print(f"   Записи:     {RECORDINGS_DIR}") >> src\main.py
echo     print(f"   Расшифровки: {TRANSCRIPTS_DIR}") >> src\main.py
echo     print(f"   Протоколы:   {PROTOCOLS_DIR}") >> src\main.py
echo     print("\n🚀 Инициализация...") >> src\main.py
echo. >> src\main.py
echo     logger.info("Meeting Assistant запущен") >> src\main.py
echo     print("\n✅ Готов к работе!") >> src\main.py
echo     print("   Используйте Ctrl+C для выхода\n") >> src\main.py
echo. >> src\main.py
echo     try: >> src\main.py
echo         import time >> src\main.py
echo         while True: >> src\main.py
echo             time.sleep(1) >> src\main.py
echo     except KeyboardInterrupt: >> src\main.py
echo         print("\n\n👋 До свидания!") >> src\main.py
echo. >> src\main.py
echo if __name__ == "__main__": >> src\main.py
echo     main() >> src\main.py

:: test_setup.py
echo #!/usr/bin/env python3 > test_setup.py
echo import sys >> test_setup.py
echo import importlib >> test_setup.py
echo. >> test_setup.py
echo def check_module(module_name): >> test_setup.py
echo     try: >> test_setup.py
echo         importlib.import_module(module_name) >> test_setup.py
echo         print(f"✅ {module_name}") >> test_setup.py
echo         return True >> test_setup.py
echo     except ImportError as e: >> test_setup.py
echo         print(f"❌ {module_name}: {e}") >> test_setup.py
echo         return False >> test_setup.py
echo. >> test_setup.py
echo def main(): >> test_setup.py
echo     print("\n🔍 Проверка установки Meeting Assistant\n") >> test_setup.py
echo. >> test_setup.py
echo     modules = [ >> test_setup.py
echo         "numpy", >> test_setup.py
echo         "sounddevice", >> test_setup.py
echo         "scipy", >> test_setup.py
echo         "faster_whisper", >> test_setup.py
echo         "langchain_ollama", >> test_setup.py
echo         "langchain_core", >> test_setup.py
echo         "dotenv", >> test_setup.py
echo         "colorama", >> test_setup.py
echo         "tqdm", >> test_setup.py
echo         "pydub" >> test_setup.py
echo     ] >> test_setup.py
echo. >> test_setup.py
echo     results = [] >> test_setup.py
echo     for module in modules: >> test_setup.py
echo         results.append(check_module(module)) >> test_setup.py
echo. >> test_setup.py
echo     print("\n" + "="*50) >> test_setup.py
echo     if all(results): >> test_setup.py
echo         print("✅ Все модули установлены корректно!") >> test_setup.py
echo     else: >> test_setup.py
echo         print("⚠️ Некоторые модули не установлены") >> test_setup.py
echo         print("   Запустите: pip install -r requirements.txt") >> test_setup.py
echo     print("="*50 + "\n") >> test_setup.py
echo. >> test_setup.py
echo     try: >> test_setup.py
echo         import subprocess >> test_setup.py
echo         result = subprocess.run(["ollama", "list"], capture_output=True, text=True) >> test_setup.py
echo         if result.returncode == 0: >> test_setup.py
echo             print("✅ Ollama доступна") >> test_setup.py
echo             print("\nДоступные модели:") >> test_setup.py
echo             print(result.stdout) >> test_setup.py
echo         else: >> test_setup.py
echo             print("❌ Ollama не отвечает") >> test_setup.py
echo     except FileNotFoundError: >> test_setup.py
echo         print("❌ Ollama не установлена") >> test_setup.py
echo. >> test_setup.py
echo if __name__ == "__main__": >> test_setup.py
echo     main() >> test_setup.py

:: README.md
echo # Meeting Assistant > README.md
echo. >> README.md
echo Локальный ассистент для записи и анализа встреч. >> README.md
echo. >> README.md
echo ## Возможности >> README.md
echo - Запись звука встречи >> README.md
echo - Автоматическая расшифровка ^(Whisper^) >> README.md
echo - Анализ и создание протокола ^(Gemma3^) >> README.md
echo. >> README.md
echo ## Установка >> README.md
echo. >> README.md
echo 1. Создать виртуальное окружение: >> README.md
echo ```bash >> README.md
echo python -m venv venv >> README.md
echo venv\Scripts\activate >> README.md
echo ``` >> README.md
echo. >> README.md
echo 2. Установить зависимости: >> README.md
echo ```bash >> README.md
echo pip install -r requirements.txt >> README.md
echo ``` >> README.md
echo. >> README.md
echo 3. Установить Ollama и модель: >> README.md
echo ```bash >> README.md
echo ollama pull gemma3:27b >> README.md
echo ``` >> README.md
echo. >> README.md
echo ## Использование >> README.md
echo. >> README.md
echo ```bash >> README.md
echo python src/main.py >> README.md
echo ``` >> README.md

echo.
echo Все файлы успешно созданы!
pause