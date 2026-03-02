"""
Модуль для записи звука встречи
"""

import sounddevice as sd
import numpy as np
import scipy.io.wavfile as wav
import threading
import time
from datetime import datetime
import os
import signal
import sys
from pathlib import Path

from src.config import RECORDINGS_DIR, SAMPLE_RATE, CHANNELS
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class MeetingRecorder:
    """Класс для записи звука встречи"""
    
    def __init__(self):
        self.recording = False
        self.audio_data = []
        self.stream = None
        self.recording_start_time = None
        self.output_dir = RECORDINGS_DIR
        
        # Создаем папку для записей, если её нет
        self.output_dir.mkdir(exist_ok=True)
        
        # Получаем список доступных устройств
        self.list_audio_devices()
    
    def list_audio_devices(self):
        """Показать доступные аудиоустройства"""
        print("\n🎧 Доступные аудиоустройства:")
        print("-" * 50)
        devices = sd.query_devices()
        for i, device in enumerate(devices):
            if device['max_input_channels'] > 0:  # Только устройства ввода
                print(f"{i}: {device['name']} (вход: {device['max_input_channels']} каналов)")
        print("-" * 50)
        
        # Показываем устройство по умолчанию
        default_device = sd.default.device[0]  # Устройство ввода по умолчанию
        if default_device is not None:
            print(f"✅ Устройство по умолчанию: {devices[default_device]['name']}")
        else:
            print("⚠️ Устройство ввода по умолчанию не найдено")
        print()
    
    def audio_callback(self, indata, frames, time_info, status):
        """Callback для сбора аудиоданных"""
        if status:
            logger.warning(f"Статус записи: {status}")
        
        if self.recording:
            self.audio_data.append(indata.copy())
    
    def start_recording(self, device=None):
        """Начать запись звука"""
        try:
            self.recording = True
            self.audio_data = []
            self.recording_start_time = datetime.now()
            
            # Если устройство не указано, используем устройство по умолчанию
            if device is None:
                device = sd.default.device[0]
            
            logger.info(f"Используем устройство ввода: {device}")
            
            # Создаем поток записи
            self.stream = sd.InputStream(
                samplerate=SAMPLE_RATE,
                channels=CHANNELS,
                callback=self.audio_callback,
                device=device
            )
            
            self.stream.start()
            
            start_time_str = self.recording_start_time.strftime('%H:%M:%S')
            print(f"\n🎙️  ЗАПИСЬ НАЧАТА в {start_time_str}")
            print("⏺️  Идет запись... (нажмите Ctrl+C для остановки)")
            print("-" * 50)
            
            logger.info(f"Запись начата, устройство: {device}")
            
        except Exception as e:
            logger.error(f"Ошибка при запуске записи: {e}")
            self.recording = False
            raise
    
    def stop_recording(self):
        """Остановить запись и сохранить файл"""
        if not self.recording:
            return None
        
        print("\n" + "-" * 50)
        print("⏹️  Останавливаем запись...")
        
        self.recording = False
        
        if self.stream:
            self.stream.stop()
            self.stream.close()
        
        if not self.audio_data:
            print("❌ Нет данных для сохранения")
            logger.warning("Запись остановлена, но данных нет")
            return None
        
        # Конвертируем в numpy массив
        audio = np.concatenate(self.audio_data, axis=0)
        
        # Нормализуем и сохраняем как int16
        audio_int16 = (audio * 32767).astype(np.int16)
        
        # Генерируем имя файла
        timestamp = self.recording_start_time.strftime("%Y%m%d_%H%M%S")
        audio_filename = self.output_dir / f"meeting_{timestamp}.wav"
        
        # Сохраняем файл
        wav.write(str(audio_filename), SAMPLE_RATE, audio_int16)
        
        # Длительность записи
        duration = len(audio) / SAMPLE_RATE
        duration_min = int(duration // 60)
        duration_sec = int(duration % 60)
        
        print(f"💾 Аудио сохранено: {audio_filename}")
        print(f"⏱️  Длительность: {duration_min} мин {duration_sec} сек")
        print(f"📊 Размер файла: {os.path.getsize(audio_filename) / 1024 / 1024:.1f} МБ")
        print("-" * 50)
        
        logger.info(f"Запись сохранена: {audio_filename}, длительность: {duration:.1f} сек")
        
        return audio_filename
    
    def run_interactive(self):
        """Интерактивный режим записи"""
        print("\n🎤 Meeting Assistant - Режим записи")
        print("=" * 50)
        
        # Показываем устройства
        self.list_audio_devices()
        
        # Запрашиваем устройство
        device_input = input("Введите номер устройства (Enter для устройства по умолчанию): ").strip()
        
        device = None
        if device_input:
            try:
                device = int(device_input)
            except ValueError:
                print("⚠️ Неверный ввод, используем устройство по умолчанию")
        
        try:
            # Начинаем запись
            self.start_recording(device)
            
            # Ждем сигнала остановки
            while self.recording:
                time.sleep(0.1)
                
        except KeyboardInterrupt:
            # Останавливаем запись по Ctrl+C
            audio_file = self.stop_recording()
            return audio_file
        
        return None


# Функция для быстрого запуска записи
def record_meeting():
    """Удобная функция для записи встречи"""
    recorder = MeetingRecorder()
    return recorder.run_interactive()


if __name__ == "__main__":
    # Тестирование модуля
    print("Тестирование записи звука...")
    audio_file = record_meeting()
    if audio_file:
        print(f"\n✅ Запись завершена: {audio_file}")
    else:
        print("\n❌ Запись не выполнена")