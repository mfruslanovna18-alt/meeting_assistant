#!/usr/bin/env python3
"""
Модуль для анализа транскрипций и создания протоколов встреч
"""

import json
import os
import sys
from pathlib import Path
from datetime import datetime
import ollama
from typing import Optional, Dict, Any, Tuple
import logging

# Добавляем путь к проекту
current_file = Path(__file__).resolve()
project_root = current_file.parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.config import PROTOCOLS_DIR, TRANSCRIPTS_DIR, LLM_MODEL, LLM_TEMPERATURE
from src.utils.logger import setup_logger
from src.utils.file_utils import select_file, list_files

logger = setup_logger()

class MeetingAnalyzer:
    """
    Анализирует транскрипцию встречи и создает структурированный протокол
    """
    
    def __init__(self, model_name: str = None):
        self.model_name = model_name or LLM_MODEL
        self._check_ollama()
    
    def _check_ollama(self):
        """Проверяет доступность Ollama"""
        try:
            ollama.list()
            logger.info("Ollama доступна")
        except Exception as e:
            logger.error(f"Ollama не доступна: {e}")
            print("\n⚠️ Ollama не запущена!")
            print("   Запустите Ollama командой: 'ollama serve'")
            print("   Или установите с https://ollama.ai/\n")
    
    def analyze_transcript(self, transcript_path: str) -> Tuple[Dict[str, Any], Optional[str]]:
        """
        Анализирует транскрипцию и возвращает структурированный протокол
        
        Args:
            transcript_path: путь к файлу с транскрипцией
        
        Returns:
            Tuple[результат анализа, путь к файлу протокола]
        """
        try:
            # Читаем транскрипцию
            with open(transcript_path, 'r', encoding='utf-8') as f:
                transcript = f.read()
            
            # Формируем промпт для анализа
            prompt = self._build_analysis_prompt(transcript)
            
            # Вызываем Ollama
            response = ollama.generate(
                model=self.model_name,
                prompt=prompt,
                options={
                    "temperature": LLM_TEMPERATURE,
                    "top_p": 0.9,
                    "num_predict": 4096
                }
            )
            
            # Парсим результат
            result_text = response['response']
            
            # Пытаемся извлечь JSON
            try:
                # Ищем JSON в ответе
                start_idx = result_text.find('{')
                end_idx = result_text.rfind('}') + 1
                
                if start_idx >= 0 and end_idx > start_idx:
                    json_str = result_text[start_idx:end_idx]
                    result = json.loads(json_str)
                else:
                    result = {"analysis": result_text}
            except json.JSONDecodeError:
                result = {"analysis": result_text}
            
            # Сохраняем результат
            output_file = self._save_protocol(result, transcript_path)
            
            return result, str(output_file)
            
        except Exception as e:
            logger.error(f"Ошибка при анализе: {e}")
            raise
    
    def _build_analysis_prompt(self, transcript: str) -> str:
        """Формирует промпт для анализа встречи"""
        return f"""
        Ты - системный аналитик. Проанализируй транскрипцию встречи и создай структурированный протокол.
        
        Транскрипция:
        {transcript}
        
        Создай JSON со следующей структурой:
        {{
            "summary": "краткое саммари встречи (2-3 предложения)",
            "key_points": ["список ключевых моментов встречи"],
            "action_items": [
                {{
                    "task": "описание задачи",
                    "assignee": "ответственный (если указан)",
                    "deadline": "срок (если указан)"
                }}
            ],
            "questions": ["вопросы, требующие уточнения"],
            "decisions": ["принятые решения"],
            "next_steps": ["следующие шаги"]
        }}
        
        Ответ должен быть только в формате JSON, без дополнительного текста.
        """
    
    def _save_protocol(self, analysis: Dict, transcript_path: str) -> Path:
        """Сохраняет протокол в файл"""
        # Создаем имя файла
        base_name = Path(transcript_path).stem
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"protocol_{base_name}_{timestamp}.json"
        filepath = PROTOCOLS_DIR / filename
        
        # Сохраняем JSON
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(analysis, f, ensure_ascii=False, indent=2)
        
        # Также сохраняем в читаемом Markdown формате
        md_filename = f"protocol_{base_name}_{timestamp}.md"
        md_filepath = PROTOCOLS_DIR / md_filename
        
        with open(md_filepath, 'w', encoding='utf-8') as f:
            f.write(f"# Протокол встречи\n\n")
            f.write(f"## Саммари\n{analysis.get('summary', 'Нет данных')}\n\n")
            
            f.write(f"## Ключевые моменты\n")
            for point in analysis.get('key_points', []):
                f.write(f"- {point}\n")
            
            f.write(f"\n## Задачи\n")
            for item in analysis.get('action_items', []):
                f.write(f"- **{item.get('task', '')}**")
                if item.get('assignee'):
                    f.write(f" (ответственный: {item['assignee']})")
                if item.get('deadline'):
                    f.write(f" - срок: {item['deadline']}")
                f.write("\n")
            
            f.write(f"\n## Вопросы\n")
            for question in analysis.get('questions', []):
                f.write(f"- {question}\n")
            
            f.write(f"\n## Решения\n")
            for decision in analysis.get('decisions', []):
                f.write(f"- {decision}\n")
            
            f.write(f"\n## Следующие шаги\n")
            for step in analysis.get('next_steps', []):
                f.write(f"- {step}\n")
        
        logger.info(f"Протокол сохранен: {filepath}")
        print(f"\n✅ Протокол сохранен: {filepath}")
        print(f"   Markdown версия: {md_filepath}")
        
        return filepath

def analyze_meeting(transcript_file: Optional[str] = None) -> Tuple[Dict[str, Any], Optional[str]]:
    """
    Функция для анализа встречи и создания протокола
    
    Args:
        transcript_file: путь к файлу с транскрипцией (опционально)
    
    Returns:
        Tuple[данные протокола, путь к файлу]
    """
    try:
        analyzer = MeetingAnalyzer()
        
        # Если файл не указан, предлагаем выбрать
        if not transcript_file:
            transcripts = list_files(TRANSCRIPTS_DIR, "*.txt")
            if not transcripts:
                print("\n❌ Нет доступных расшифровок")
                return {}, None
            
            print("\n📝 Доступные расшифровки:")
            selected = select_file(transcripts, "расшифровку")
            if not selected:
                return {}, None
            transcript_file = str(selected)
        
        # Выполняем анализ
        print(f"\n🤖 Анализирую встречу... Это может занять некоторое время.")
        result, output_file = analyzer.analyze_transcript(transcript_file)
        
        if output_file:
            print(f"\n✅ Протокол создан: {output_file}")
            
            # Показываем краткий результат
            print(f"\n📊 Краткий результат:")
            print(f"   • Саммари: {result.get('summary', 'Нет данных')[:100]}...")
            print(f"   • Ключевых моментов: {len(result.get('key_points', []))}")
            print(f"   • Задач: {len(result.get('action_items', []))}")
            print(f"   • Решений: {len(result.get('decisions', []))}")
            
            return result, output_file
        else:
            print(f"\n❌ Ошибка при анализе")
            return {}, None
            
    except Exception as e:
        logger.error(f"Ошибка при анализе встречи: {e}")
        print(f"\n❌ Ошибка: {e}")
        return {}, None

if __name__ == "__main__":
    # Тестирование
    analyze_meeting()