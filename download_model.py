"""
Скачивание модели Whisper вручную
"""

import os
from pathlib import Path

# Устанавливаем переменные окружения для использования зеркала
os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'

from huggingface_hub import snapshot_download

def download_whisper_model():
    """Скачивание модели Whisper"""
    model_name = "Systran/faster-whisper-large-v3"
    cache_dir = Path.home() / ".cache" / "huggingface" / "hub"
    
    print(f"📥 Скачиваю модель {model_name}...")
    print(f"   в папку: {cache_dir}")
    print("   Это может занять 10-15 минут (модель ~2.9 ГБ)")
    
    try:
        model_path = snapshot_download(
            repo_id=model_name,
            local_dir_use_symlinks=False,
            resume_download=True,
            ignore_patterns=["*.safetensors", "*.bin"]
        )
        print(f"✅ Модель успешно скачана в: {model_path}")
        return model_path
    except Exception as e:
        print(f"❌ Ошибка при скачивании: {e}")
        return None

if __name__ == "__main__":
    download_whisper_model()