"""
Клиент для работы с LLM (Ollama)
Расположение: /src/rag/llm_client.py
"""

import json
import requests
import logging
from typing import Optional, Dict, Any, List
import time

logger = logging.getLogger(__name__)

class LLMClient:
    """Клиент для работы с локальной LLM через Ollama"""
    
    def __init__(self, model: str = "gemma3:12b", base_url: str = "http://localhost:11434", timeout: int = 300):
        """
        Инициализация клиента Ollama
        
        Args:
            model: Название модели (рекомендуется gemma3:12b для ноутбука)
            base_url: Базовый URL Ollama API
            timeout: Таймаут в секундах (по умолчанию 300)
        """
        self.model = model
        self.base_url = base_url
        self.timeout = timeout
        self.api_url = f"{base_url}/api/generate"
        self.chat_url = f"{base_url}/api/chat"
    
    def generate(self, prompt: str, system_prompt: Optional[str] = None,
                temperature: float = 0.1, max_tokens: int = 2000) -> str:
        """
        Генерирует ответ от LLM
        
        Args:
            prompt: Промпт для генерации
            system_prompt: Системный промпт (опционально)
            temperature: Температура генерации
            max_tokens: Максимальное количество токенов
        
        Returns:
            Сгенерированный текст
        """
        try:
            # Проверяем доступность Ollama
            if not self._check_ollama_available():
                return self._get_fallback_message()
            
            # Уменьшаем размер промпта если он слишком большой
            if len(prompt) > 8000:
                logger.warning(f"Prompt too long ({len(prompt)} chars), truncating")
                prompt = prompt[:8000] + "...[truncated]"
            
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens,
                    "top_p": 0.9,
                    "top_k": 40
                }
            }
            
            if system_prompt:
                payload["system"] = system_prompt
            
            logger.info(f"Sending request to Ollama (timeout={self.timeout}s, model={self.model})")
            start_time = time.time()
            
            response = requests.post(
                self.api_url, 
                json=payload, 
                timeout=self.timeout,
                headers={"Content-Type": "application/json"}
            )
            
            elapsed = time.time() - start_time
            logger.info(f"Ollama response received in {elapsed:.1f}s")
            
            response.raise_for_status()
            
            result = response.json()
            return result.get('response', '')
            
        except requests.exceptions.ConnectionError:
            logger.error("Cannot connect to Ollama")
            return self._get_fallback_message("⚠️ **Ollama не запущен**\n\nЗапустите Ollama командой: `ollama serve`")
        
        except requests.exceptions.Timeout:
            logger.error(f"Ollama timeout after {self.timeout}s")
            return self._get_timeout_message()
        
        except requests.exceptions.RequestException as e:
            logger.error(f"Ollama request error: {e}")
            return self._get_fallback_message(f"⚠️ **Ошибка связи с Ollama**\n\n{str(e)}")
        
        except Exception as e:
            logger.error(f"LLM generation error: {e}")
            return self._get_fallback_message(f"⚠️ **Ошибка при генерации ответа**\n\n{str(e)}")
    
    def _check_ollama_available(self) -> bool:
        """Проверяет доступность Ollama"""
        try:
            response = requests.get(
                f"{self.base_url}/api/tags", 
                timeout=5
            )
            if response.status_code == 200:
                models = response.json().get('models', [])
                # Проверяем, есть ли нужная модель
                model_names = [m.get('name') for m in models]
                if self.model not in model_names:
                    logger.warning(f"Model {self.model} not found in Ollama")
                    # Показываем доступные модели
                    available = ", ".join(model_names[:5])
                    logger.info(f"Available models: {available}")
                    return False
                return True
            return False
        except:
            return False
    
    def _get_fallback_message(self, custom_message: str = None) -> str:
        """Возвращает сообщение о недоступности Ollama"""
        if custom_message:
            return custom_message
        
        return ("⚠️ **Ollama не доступен**\n\n"
                "Для использования функций с LLM необходимо:\n\n"
                "1. **Запустить Ollama**:\n"
                "   ```\n"
                "   ollama serve\n"
                "   ```\n\n"
                "2. **Установить модель** (рекомендуется gemma3:12b для ноутбука):\n"
                "   ```\n"
                "   ollama pull gemma3:12b\n"
                "   ```\n\n"
                "3. **Проверить установку**:\n"
                "   ```\n"
                "   ollama list\n"
                "   ```\n\n"
                "После запуска Ollama перезапустите программу.")
    
    def _get_timeout_message(self) -> str:
        """Возвращает сообщение о таймауте"""
        return (f"⏱️ **Превышено время ожидания Ollama** ({self.timeout}с)\n\n"
                "Модель долго генерирует ответ. Рекомендации:\n\n"
                "1. **Использовать меньшую модель** (уже установлена gemma3:12b):\n"
                "   ```bash\n"
                "   ollama pull gemma3:12b\n"
                "   ```\n\n"
                "2. **Увеличить таймаут** в config.py:\n"
                "   ```python\n"
                "   LLM_TIMEOUT = 600  # 10 минут\n"
                "   ```\n\n"
                "3. **Проверить системные ресурсы**:\n"
                "   - Оперативная память: минимум 8GB для gemma3:12b\n"
                "   - Свободное место на диске\n"
                "   - Закройте другие ресурсоемкие приложения\n\n"
                "4. **Попробовать ещё раз** - иногда первый запуск дольше\n\n"
                "Сейчас показаны найденные фрагменты кода без анализа LLM.")