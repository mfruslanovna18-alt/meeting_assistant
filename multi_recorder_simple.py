"""
Упрощенная версия записи с правильными индексами VB-Cable
"""

import sounddevice as sd
import numpy as np
import soundfile as sf
from datetime import datetime
import time
from pathlib import Path

class SimpleDualRecorder:
    def __init__(self):
        self.sample_rate = 16000
        self.channels = 1
        self.recording = False
        self.audio_mic = []
        self.audio_cable = []
        
        # Правильные индексы из теста
        self.mic_device = 10      # Набор микрофонов Intel Smart Sound (работает)
        self.cable_device = 1     # Меняем на 1 (рабочий индекс VB-Cable)
        
    def start_recording(self):
        """Начать запись"""
        print(f"\n🎤 Микрофон: устройство {self.mic_device}")
        print(f"🔊 VB-Cable: устройство {self.cable_device}")
        
        self.recording = True
        self.audio_mic = []
        self.audio_cable = []
        
        try:
            # Поток для микрофона
            self.stream_mic = sd.InputStream(
                device=self.mic_device,
                samplerate=self.sample_rate,
                channels=self.channels,
                callback=self.callback_mic
            )
            
            # Поток для кабеля
            self.stream_cable = sd.InputStream(
                device=self.cable_device,  # Теперь 1, а не 39
                samplerate=self.sample_rate,
                channels=self.channels,
                callback=self.callback_cable
            )
            
            self.stream_mic.start()
            self.stream_cable.start()
            
            print("\n" + "=" * 50)
            print("🎙️  ЗАПИСЬ НАЧАТА")
            print("=" * 50)
            print("⏺️  Идет запись... (нажми Ctrl+C для остановки)")
            return True
            
        except Exception as e:
            print(f"❌ Ошибка: {e}")
            self.recording = False
            return False
    
    def callback_mic(self, indata, frames, time, status):
        if self.recording:
            self.audio_mic.append(indata.copy())
    
    def callback_cable(self, indata, frames, time, status):
        if self.recording:
            self.audio_cable.append(indata.copy())
    
    def stop_recording(self):
        """Остановить запись"""
        print("\n⏹️  Останавливаем запись...")
        
        self.recording = False
        time.sleep(0.5)
        
        if hasattr(self, 'stream_mic'):
            self.stream_mic.stop()
            self.stream_mic.close()
        
        if hasattr(self, 'stream_cable'):
            self.stream_cable.stop()
            self.stream_cable.close()
        
        if not self.audio_mic or not self.audio_cable:
            print("❌ Нет данных")
            return None
        
        # Объединяем данные
        mic_audio = np.concatenate(self.audio_mic, axis=0)
        cable_audio = np.concatenate(self.audio_cable, axis=0)
        
        print(f"📊 Получено данных: микрофон {len(mic_audio)} сэмплов, кабель {len(cable_audio)} сэмплов")
        
        # Выравниваем длину
        min_len = min(len(mic_audio), len(cable_audio))
        mic_audio = mic_audio[:min_len]
        cable_audio = cable_audio[:min_len]
        
        # Смешиваем (60% микрофон, 40% собеседники)
        mixed = (mic_audio * 0.6 + cable_audio * 0.4)
        
        # Сохраняем
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        filename = Path("recordings") / f"meeting_{timestamp}.wav"
        filename.parent.mkdir(exist_ok=True)
        sf.write(str(filename), mixed, self.sample_rate)
        
        mic_file = Path("recordings") / f"mic_{timestamp}.wav"
        cable_file = Path("recordings") / f"cable_{timestamp}.wav"
        sf.write(str(mic_file), mic_audio, self.sample_rate)
        sf.write(str(cable_file), cable_audio, self.sample_rate)
        
        print(f"\n✅ Сохранено: {filename}")
        return filename
    
    def run(self):
        """Запуск"""
        print("\n🔧 Настройка записи:")
        print(f"   🎤 Микрофон: индекс {self.mic_device}")
        print(f"   🔊 VB-Cable: индекс {self.cable_device}")
        
        input("\n📝 Нажми Enter для начала записи...")
        
        try:
            if self.start_recording():
                while self.recording:
                    time.sleep(0.1)
        except KeyboardInterrupt:
            return self.stop_recording()

if __name__ == "__main__":
    recorder = SimpleDualRecorder()
    recorder.run()