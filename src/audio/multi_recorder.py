"""
Улучшенная версия DUAL-записи с автоопределением устройств
"""

import pyaudio
import numpy as np
from datetime import datetime
import threading
import time
from pathlib import Path
import soundfile as sf
import wave
import json
import os

class SmartDualRecorder:
    def __init__(self):
        self.CHUNK = 1024
        self.FORMAT = pyaudio.paInt16
        self.CHANNELS = 1
        self.RATE = 16000
        self.recording = False
        self.frames_mic = []
        self.frames_cable = []
        self.audio = pyaudio.PyAudio()
        
        # Файл для сохранения настроек
        self.config_file = Path("recorder_config.json")
        
        # Загружаем сохраненные настройки или используем значения по умолчанию
        self.load_config()
        
    def load_config(self):
        """Загрузить сохраненную конфигурацию"""
        default_config = {
            "mic_device": 2,      # Индекс 2 работает отлично!
            "cable_device": 1,     # Индекс 1 работает отлично!
            "auto_detect": True,
            "mic_level": 60,       # Уровень микрофона в процентах
            "cable_level": 40      # Уровень кабеля в процентах
        }
        
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    saved = json.load(f)
                    self.mic_device = saved.get("mic_device", default_config["mic_device"])
                    self.cable_device = saved.get("cable_device", default_config["cable_device"])
                    self.auto_detect = saved.get("auto_detect", default_config["auto_detect"])
                    self.mic_level = saved.get("mic_level", default_config["mic_level"])
                    self.cable_level = saved.get("cable_level", default_config["cable_level"])
                print(f"📁 Загружена конфигурация: микрофон {self.mic_device}, кабель {self.cable_device}")
            except:
                self._set_defaults(default_config)
        else:
            self._set_defaults(default_config)
    
    def _set_defaults(self, default_config):
        """Установить значения по умолчанию"""
        self.mic_device = default_config["mic_device"]
        self.cable_device = default_config["cable_device"]
        self.auto_detect = default_config["auto_detect"]
        self.mic_level = default_config["mic_level"]
        self.cable_level = default_config["cable_level"]
    
    def save_config(self):
        """Сохранить конфигурацию"""
        config = {
            "mic_device": self.mic_device,
            "cable_device": self.cable_device,
            "auto_detect": self.auto_detect,
            "mic_level": self.mic_level,
            "cable_level": self.cable_level
        }
        
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        print(f"💾 Конфигурация сохранена в {self.config_file}")
    
    def auto_detect_devices(self):
        """Автоматическое определение рабочих устройств"""
        print("\n🔍 Автоматическое определение устройств...")
        
        working_mics = []
        working_cables = []
        
        # Известные рабочие индексы из предыдущих тестов
        known_working_mics = [2, 8, 9, 10]   # Проверенные микрофоны
        known_working_cables = [1, 9, 37]     # Проверенные кабели
        
        print("\n📊 Проверка микрофонов:")
        for idx in known_working_mics:
            try:
                # Пробуем открыть устройство
                stream = self.audio.open(
                    format=self.FORMAT,
                    channels=self.CHANNELS,
                    rate=self.RATE,
                    input=True,
                    input_device_index=idx,
                    frames_per_buffer=self.CHUNK,
                    start=False
                )
                stream.close()
                
                # Проверяем название
                dev_info = self.audio.get_device_info_by_index(idx)
                name = dev_info['name']
                try:
                    name_display = name.encode('latin1').decode('cp1251')
                except:
                    name_display = name
                
                print(f"   ✅ Индекс {idx}: {name_display[:40]} - ДОСТУПЕН")
                working_mics.append(idx)
                
            except Exception as e:
                print(f"   ❌ Индекс {idx}: не доступен")
        
        print("\n📊 Проверка VB-Cable:")
        for idx in known_working_cables:
            try:
                stream = self.audio.open(
                    format=self.FORMAT,
                    channels=self.CHANNELS,
                    rate=self.RATE,
                    input=True,
                    input_device_index=idx,
                    frames_per_buffer=self.CHUNK,
                    start=False
                )
                stream.close()
                
                dev_info = self.audio.get_device_info_by_index(idx)
                name = dev_info['name']
                try:
                    name_display = name.encode('latin1').decode('cp1251')
                except:
                    name_display = name
                
                print(f"   ✅ Индекс {idx}: {name_display[:40]} - ДОСТУПЕН")
                working_cables.append(idx)
                
            except Exception as e:
                print(f"   ❌ Индекс {idx}: не доступен")
        
        # Выбираем лучшие варианты
        if working_mics:
            self.mic_device = working_mics[0]  # Берём первый доступный
            print(f"\n🎤 Выбран микрофон: {self.mic_device}")
        
        if working_cables:
            self.cable_device = working_cables[0]  # Берём первый доступный
            print(f"🔊 Выбран VB-Cable: {self.cable_device}")
        
        return bool(working_mics and working_cables)
    
    def test_device_quick(self, device_id, device_type="микрофон"):
        """Быстрый тест устройства с обратной связью"""
        print(f"\n🔍 Тест {device_type} (индекс {device_id})...")
        print(f"   Говорите в микрофон или включите звук на 2 секунды")
        
        try:
            stream = self.audio.open(
                format=self.FORMAT,
                channels=self.CHANNELS,
                rate=self.RATE,
                input=True,
                input_device_index=device_id,
                frames_per_buffer=self.CHUNK
            )
            
            # Записываем 2 секунды
            frames = []
            max_level = 0
            
            for i in range(int(self.RATE / self.CHUNK * 2)):
                data = stream.read(self.CHUNK, exception_on_overflow=False)
                frames.append(data)
                
                # Измеряем уровень
                audio_chunk = np.frombuffer(data, dtype=np.int16)
                level = np.max(np.abs(audio_chunk)) / 32768.0
                max_level = max(max_level, level)
                
                # Показываем прогресс
                bars = int(level * 50)
                print(f"   Уровень: [{'#' * bars}{' ' * (50 - bars)}] {level:.4f}", end='\r')
            
            stream.stop_stream()
            stream.close()
            
            print(f"\n   📊 Максимальный уровень: {max_level:.4f}")
            
            if max_level > 0.01:
                print(f"   ✅ {device_type} работает ОТЛИЧНО!")
                return True
            elif max_level > 0.001:
                print(f"   ⚠️ {device_type} работает, но тихо")
                return True
            else:
                print(f"   ❌ {device_type} не обнаруживает звук")
                return False
                
        except Exception as e:
            print(f"   ❌ Ошибка: {e}")
            return False
    
    def start_recording(self):
        """Начать запись"""
        self.recording = True
        self.frames_mic = []
        self.frames_cable = []
        self.mic_data_count = 0
        self.cable_data_count = 0
        self.start_time = time.time()
        
        print(f"\n🎤 Микрофон: устройство {self.mic_device}")
        print(f"🔊 VB-Cable: устройство {self.cable_device}")
        print(f"⚙️ Баланс: микрофон {self.mic_level}% / кабель {self.cable_level}%")
        
        # Флаги для мониторинга
        self.mic_has_sound = False
        self.cable_has_sound = False
        
        def record_mic():
            """Запись с микрофона"""
            try:
                stream = self.audio.open(
                    format=self.FORMAT,
                    channels=self.CHANNELS,
                    rate=self.RATE,
                    input=True,
                    input_device_index=self.mic_device,
                    frames_per_buffer=self.CHUNK
                )
                
                while self.recording:
                    data = stream.read(self.CHUNK, exception_on_overflow=False)
                    self.frames_mic.append(data)
                    self.mic_data_count += 1
                    
                    # Проверяем наличие звука
                    if self.mic_data_count % 10 == 0:
                        audio_chunk = np.frombuffer(data, dtype=np.int16)
                        level = np.max(np.abs(audio_chunk)) / 32768.0
                        if level > 0.005:
                            self.mic_has_sound = True
                
                stream.stop_stream()
                stream.close()
            except Exception as e:
                print(f"\n❌ Ошибка микрофона: {e}")
        
        def record_cable():
            """Запись с кабеля"""
            try:
                stream = self.audio.open(
                    format=self.FORMAT,
                    channels=self.CHANNELS,
                    rate=self.RATE,
                    input=True,
                    input_device_index=self.cable_device,
                    frames_per_buffer=self.CHUNK
                )
                
                while self.recording:
                    data = stream.read(self.CHUNK, exception_on_overflow=False)
                    self.frames_cable.append(data)
                    self.cable_data_count += 1
                    
                    # Проверяем наличие звука
                    if self.cable_data_count % 10 == 0:
                        audio_chunk = np.frombuffer(data, dtype=np.int16)
                        level = np.max(np.abs(audio_chunk)) / 32768.0
                        if level > 0.005:
                            self.cable_has_sound = True
                
                stream.stop_stream()
                stream.close()
            except Exception as e:
                print(f"\n❌ Ошибка кабеля: {e}")
        
        # Запускаем потоки
        self.thread_mic = threading.Thread(target=record_mic)
        self.thread_cable = threading.Thread(target=record_cable)
        
        self.thread_mic.start()
        self.thread_cable.start()
        
        print("\n" + "=" * 50)
        print("🎙️  ЗАПИСЬ НАЧАТА")
        print("=" * 50)
        print("⏺️  Идет запись... (нажми Ctrl+C для остановки)")
        print("📊 Статус будет обновляться каждые 5 секунд")
        print("=" * 50)
        
        # Запускаем мониторинг
        self.monitor_active = True
        self.monitor_thread = threading.Thread(target=self.monitor_recording)
        self.monitor_thread.start()
    
    def monitor_recording(self):
        """Мониторинг процесса записи"""
        while self.recording and self.monitor_active:
            time.sleep(5)
            elapsed = time.time() - self.start_time
            
            mic_status = "✅" if self.mic_has_sound else "⏳"
            cable_status = "✅" if self.cable_has_sound else "⏳"
            
            print(f"\n📊 [{elapsed:.0f} сек] Статус: Микрофон {mic_status}, Кабель {cable_status}")
            print(f"   Фреймов: микрофон {self.mic_data_count}, кабель {self.cable_data_count}")
    
    def stop_recording(self):
        """Остановить запись и сохранить"""
        print("\n" + "=" * 50)
        print("⏹️  Останавливаем запись...")
        
        self.recording = False
        self.monitor_active = False
        
        self.thread_mic.join()
        self.thread_cable.join()
        
        if hasattr(self, 'monitor_thread'):
            self.monitor_thread.join(timeout=1)
        
        elapsed = time.time() - self.start_time
        print(f"\n📊 ИТОГОВАЯ СТАТИСТИКА:")
        print(f"   Длительность: {elapsed:.1f} сек")
        print(f"   Микрофон получал звук: {'✅' if self.mic_has_sound else '❌'}")
        print(f"   Кабель получал звук: {'✅' if self.cable_has_sound else '❌'}")
        print(f"   Фреймов микрофона: {self.mic_data_count}")
        print(f"   Фреймов кабеля: {self.cable_data_count}")
        
        if not self.frames_mic or not self.frames_cable:
            print("❌ Нет данных для сохранения")
            return None
        
        if not self.mic_has_sound:
            print("⚠️  ВНИМАНИЕ: Микрофон не записал звук!")
        
        if not self.cable_has_sound:
            print("⚠️  ВНИМАНИЕ: VB-Cable не записал звук!")
            print("   Проверьте, направлен ли звук Zoom в CABLE Input")
        
        # Конвертируем
        mic_audio = np.frombuffer(b''.join(self.frames_mic), dtype=np.int16)
        cable_audio = np.frombuffer(b''.join(self.frames_cable), dtype=np.int16)
        
        # Выравниваем
        min_len = min(len(mic_audio), len(cable_audio))
        mic_audio = mic_audio[:min_len]
        cable_audio = cable_audio[:min_len]
        
        # Нормализуем
        mic_float = mic_audio.astype(np.float32) / 32768.0
        cable_float = cable_audio.astype(np.float32) / 32768.0
        
        # Смешиваем с пользовательским балансом
        mic_weight = self.mic_level / 100.0
        cable_weight = self.cable_level / 100.0
        total_weight = mic_weight + cable_weight
        mic_weight /= total_weight
        cable_weight /= total_weight
        
        mixed = (mic_float * mic_weight + cable_float * cable_weight)
        
        # Нормализуем финальный уровень
        max_val = np.max(np.abs(mixed))
        if max_val > 0.95:
            mixed = mixed / max_val * 0.95
        
        # Сохраняем
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        Path("recordings").mkdir(exist_ok=True)
        
        filename = Path("recordings") / f"meeting_{timestamp}.wav"
        sf.write(str(filename), mixed, self.RATE)
        
        # Опционально сохраняем отдельные дорожки
        save_separate = input("\n💾 Сохранить отдельные дорожки? (д/н): ").strip().lower()
        if save_separate in ['д', 'да', 'y', 'yes', '']:
            mic_file = Path("recordings") / f"mic_{timestamp}.wav"
            cable_file = Path("recordings") / f"cable_{timestamp}.wav"
            sf.write(str(mic_file), mic_float, self.RATE)
            sf.write(str(cable_file), cable_float, self.RATE)
            print(f"   Микрофон: {mic_file}")
            print(f"   Кабель: {cable_file}")
        
        print(f"\n✅ Запись сохранена: {filename}")
        
        return filename
    
    def run_interactive(self):
        """Улучшенный интерактивный режим"""
        print("\n" + "=" * 60)
        print("🎙️  SMART DUAL RECORDER")
        print("=" * 60)
        
        # Автоматическое определение
        if self.auto_detect:
            print("\n🔧 Режим: автоматическое определение устройств")
            self.auto_detect_devices()
            
            # Быстрая проверка
            test_now = input("\n🔊 Проверить устройства? (д/н): ").strip().lower()
            if test_now in ['д', 'да', 'y', 'yes', '']:
                self.test_device_quick(self.mic_device, "микрофон")
                self.test_device_quick(self.cable_device, "VB-Cable")
        else:
            # Ручной выбор
            print("\n🎧 Доступные устройства:")
            for i in range(self.audio.get_device_count()):
                dev = self.audio.get_device_info_by_index(i)
                if dev['maxInputChannels'] > 0:
                    name = dev['name']
                    try:
                        name_display = name.encode('latin1').decode('cp1251')
                    except:
                        name_display = name
                    print(f"{i}: {name_display[:50]}")
            
            self.mic_device = int(input("\nВведите номер микрофона: "))
            self.cable_device = int(input("Введите номер VB-Cable: "))
        
        # Настройка баланса
        print(f"\n⚙️ Текущий баланс: микрофон {self.mic_level}% / кабель {self.cable_level}%")
        change_balance = input("Изменить баланс? (д/н): ").strip().lower()
        if change_balance in ['д', 'да', 'y', 'yes']:
            try:
                self.mic_level = int(input("Микрофон % (0-100): "))
                self.cable_level = 100 - self.mic_level
                print(f"   Новый баланс: микрофон {self.mic_level}%, кабель {self.cable_level}%")
            except:
                print("   Использую текущий баланс")
        
        # Сохраняем настройки
        save_config = input("\n💾 Сохранить эту конфигурацию? (д/н): ").strip().lower()
        if save_config in ['д', 'да', 'y', 'yes', '']:
            self.save_config()
        
        # Начинаем запись
        input("\n📝 Нажми Enter для начала записи...")
        
        try:
            self.start_recording()
            while self.recording:
                time.sleep(0.1)
        except KeyboardInterrupt:
            return self.stop_recording()


# Функция для запуска из основного меню
def record_meeting_smart():
    """Умная запись встречи"""
    recorder = SmartDualRecorder()
    return recorder.run_interactive()


if __name__ == "__main__":
    record_meeting_smart()

# Функции для обратной совместимости
def record_meeting_dual():
    """Функция для DUAL-записи (вызывается из main.py)"""
    print("🎙️ Запуск DUAL-записи...")
    recorder = SmartDualRecorder()
    return recorder.run_interactive()