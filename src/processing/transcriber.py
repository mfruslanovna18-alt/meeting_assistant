#!/usr/bin/env python3
"""
Модуль для расшифровки аудиофайлов через faster-whisper
"""

import os
import sys
from pathlib import Path
from datetime import datetime
import logging
from typing import Optional, Tuple

# Добавляем путь к проекту
current_file = Path(__file__).resolve()
project_root = current_file.parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

try:
    from faster_whisper import WhisperModel
    import soundfile as sf
    import numpy as np
except ImportError as e:
    print(f"❌ Ошибка импорта: {e}")
    print("Установите зависимости: pip install faster-whisper soundfile")
    sys.exit(1)

from src.config import (
    TRANSCRIPTS_DIR, RECORDINGS_DIR,
    WHISPER_MODEL_SIZE, WHISPER_DEVICE, WHISPER_COMPUTE_TYPE
)
from src.utils.logger import setup_logger
from src.utils.file_utils import select_file, list_files

logger = setup_logger()

class MeetingTranscriber:
    """Класс для расшифровки аудио встреч"""
    
    def __init__(self, model_size: str = None, device: str = None, compute_type: str = None):
        """Инициализация модели Whisper"""
        self.model_size = model_size or WHISPER_MODEL_SIZE
        self.device = device or WHISPER_DEVICE
        self.compute_type = compute_type or WHISPER_COMPUTE_TYPE
        
        logger.info(f"Загрузка модели Whisper: {self.model_size}")
        logger.info(f"Устройство: {self.device}, compute_type: {self.compute_type}")
        
        try:
            self.model = WhisperModel(
                self.model_size,
                device=self.device,
                compute_type=self.compute_type,
                download_root=None,  # Скачивает в стандартную директорию
                cpu_threads=4 if self.device == "cpu" else 0,
                num_workers=1
            )
            logger.info("Модель Whisper успешно загружена")
        except Exception as e:
            logger.error(f"Ошибка загрузки модели: {e}")
            raise
    
    def transcribe(self, audio_path: str, language: str = "ru") -> Tuple[str, Optional[str]]:
        """
        Расшифровка аудиофайла
        
        Args:
            audio_path: путь к аудиофайлу
            language: язык аудио (по умолчанию русский)
        
        Returns:
            Tuple[полный текст, путь к файлу с расшифровкой]
        """
        audio_path = Path(audio_path)
        if not audio_path.exists():
            logger.error(f"Аудиофайл не найден: {audio_path}")
            return "", None
        
        logger.info(f"Начало расшифровки файла: {audio_path}")
        print(f"\n🔄 Расшифровка аудио... Это может занять несколько минут.")
        
        try:
            # Загружаем аудио для проверки
            audio_data, sample_rate = sf.read(audio_path)
            duration = len(audio_data) / sample_rate
            logger.info(f"Длительность аудио: {duration:.1f} секунд ({duration/60:.1f} минут)")
            print(f"📊 Длительность: {duration/60:.1f} минут")
            
            # Транскрибация
            segments, info = self.model.transcribe(
                str(audio_path),
                language=language,
                task="transcribe",
                beam_size=5,
                best_of=5,
                temperature=0.0,
                condition_on_previous_text=True,
                initial_prompt="Это расшифровка встречи на русском языке."
            )
            
            logger.info(f"Язык распознан: {info.language}, вероятность: {info.language_probability:.2f}")
            
            # Собираем текст
            full_text = ""
            segment_texts = []
            
            print(f"\n📝 Процесс расшифровки:")
            for i, segment in enumerate(segments):
                segment_text = segment.text
                full_text += segment_text + " "
                segment_texts.append(f"[{segment.start:.1f}s - {segment.end:.1f}s] {segment_text}")
                
                # Показываем прогресс каждые 5 сегментов
                if (i + 1) % 5 == 0:
                    print(f"   Обработано {i + 1} сегментов...")
            
            print(f"   ✅ Обработано {len(segment_texts)} сегментов")
            
            # Сохраняем результат
            output_file = self._save_transcript(full_text, audio_path)
            
            # Сохраняем детальную версию с таймкодами
            self._save_detailed_transcript(segment_texts, audio_path)
            
            logger.info(f"Расшифровка завершена. Сохранено в: {output_file}")
            return full_text, str(output_file)
            
        except Exception as e:
            logger.error(f"Ошибка при расшифровке: {e}")
            print(f"\n❌ Ошибка при расшифровке: {e}")
            return "", None
    
    def _save_transcript(self, text: str, audio_path: Path) -> Path:
        """Сохраняет расшифровку в файл"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base_name = audio_path.stem.replace(' ', '_')
        filename = f"transcript_{base_name}_{timestamp}.txt"
        filepath = TRANSCRIPTS_DIR / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(f"Расшифровка встречи\n")
            f.write(f"Источник: {audio_path.name}\n")
            f.write(f"Дата расшифровки: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 60 + "\n\n")
            f.write(text)
        
        logger.info(f"Расшифровка сохранена: {filepath}")
        print(f"\n✅ Расшифровка сохранена: {filepath}")
        return filepath
    
    def _save_detailed_transcript(self, segments: list, audio_path: Path) -> Path:
        """Сохраняет детальную расшифровку с таймкодами"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base_name = audio_path.stem.replace(' ', '_')
        filename = f"transcript_{base_name}_{timestamp}_detailed.txt"
        filepath = TRANSCRIPTS_DIR / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(f"Детальная расшифровка встречи\n")
            f.write(f"Источник: {audio_path.name}\n")
            f.write(f"Дата расшифровки: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 60 + "\n\n")
            
            for segment in segments:
                f.write(segment + "\n")
        
        logger.info(f"Детальная расшифровка сохранена: {filepath}")
        return filepath

def transcribe_meeting(audio_file: Optional[str] = None) -> Tuple[str, Optional[str]]:
    """
    Функция для расшифровки встречи
    Может быть вызвана с указанием файла или без него (тогда предложит выбрать)
    
    Args:
        audio_file: путь к аудиофайлу (опционально)
    
    Returns:
        Tuple[текст расшифровки, путь к файлу]
    """
    try:
        transcriber = MeetingTranscriber()
        
        # Если файл не указан, предлагаем выбрать
        if not audio_file:
            recordings = list_files(RECORDINGS_DIR, "*.wav")
            if not recordings:
                print("\n❌ Нет доступных записей")
                return "", None
            
            selected = select_file(recordings, "запись")
            if not selected:
                return "", None
            audio_file = str(selected)
        
        # Выполняем расшифровку
        text, output_file = transcriber.transcribe(audio_file)
        
        if output_file:
            print(f"\n✅ Расшифровка завершена: {output_file}")
            return text, output_file
        else:
            print(f"\n❌ Ошибка при расшифровке")
            return "", None
            
    except Exception as e:
        logger.error(f"Ошибка при расшифровке: {e}")
        print(f"\n❌ Ошибка: {e}")
        return "", None

if __name__ == "__main__":
    # Тестирование
    transcribe_meeting()