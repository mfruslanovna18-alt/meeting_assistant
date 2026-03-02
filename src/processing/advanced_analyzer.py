#!/usr/bin/env python3
"""
Расширенный анализ транскрипций с использованием Ollama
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

from src.config import PROTOCOLS_DIR, TRANSCRIPTS_DIR, ANALYSIS_DIR, DIAGRAMS_DIR, LLM_MODEL, LLM_TEMPERATURE
from src.utils.logger import setup_logger
from src.utils.file_utils import select_file, list_files

logger = setup_logger()

class AdvancedMeetingAnalyzer:
    """
    Расширенный анализ встреч с генерацией артефактов
    """
    
    ANALYSIS_TYPES = {
        "1": "📋 Функциональные требования",
        "2": "🔧 Нефункциональные требования",
        "3": "📖 User Stories",
        "4": "🔄 BPMN диаграмма (PlantUML)",
        "5": "🔌 API контракты",
        "6": "🏗️ Архитектурные решения",
        "7": "📊 Сущности и атрибуты",
        "8": "⚠️ Риски и ограничения",
        "9": "💬 Кастомный запрос"
    }
    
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
    
    def analyze_transcript(self, transcript_path: str, analysis_type: str, 
                          custom_query: str = "") -> Tuple[Dict[str, Any], Optional[str]]:
        """
        Анализирует транскрипцию согласно выбранному типу
        
        Args:
            transcript_path: путь к файлу с транскрипцией
            analysis_type: тип анализа (1-9)
            custom_query: пользовательский запрос для типа 9
        
        Returns:
            Tuple[результат анализа, путь к файлу]
        """
        try:
            # Читаем транскрипцию
            with open(transcript_path, 'r', encoding='utf-8') as f:
                transcript = f.read()
            
            # Формируем промпт
            prompt = self._build_prompt(transcript, analysis_type, custom_query)
            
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
            output_file = self._save_analysis(result, transcript_path, analysis_type)
            
            # Если это BPMN, сохраняем отдельно диаграмму
            if analysis_type == "4" and "plantuml_code" in result:
                self._save_plantuml(result["plantuml_code"], transcript_path)
            
            return result, str(output_file)
            
        except Exception as e:
            logger.error(f"Ошибка при анализе: {e}")
            raise
    
    def _build_prompt(self, transcript: str, analysis_type: str, custom_query: str) -> str:
        """Формирует промпт для анализа"""
        
        prompts = {
            "1": """
                Ты - системный аналитик. Извлеки из транскрипции встречи функциональные требования.
                
                Для каждого требования укажи:
                - ID (FR-001, FR-002...)
                - Название
                - Описание
                - Приоритет (high/medium/low)
                - Источник (кто озвучил)
                
                Формат ответа: JSON
            """,
            
            "2": """
                Ты - системный аналитик. Извлеки из транскрипции нефункциональные требования.
                
                Для каждого требования укажи:
                - ID (NFR-001, NFR-002...)
                - Название
                - Описание
                - Категория (performance, security, usability и т.д.)
                
                Формат ответа: JSON
            """,
            
            "3": """
                Ты - системный аналитик. Создай User Stories на основе транскрипции.
                
                Для каждой User Story укажи:
                - ID (US-001, US-002...)
                - Формат: "Как [роль], я хочу [действие], чтобы [ценность]"
                - Приоритет
                - Acceptance Criteria
                
                Формат ответа: JSON
            """,
            
            "4": """
                Ты - системный аналитик. Опиши бизнес-процесс из транскрипции в формате BPMN PlantUML.
                
                Сгенерируй код PlantUML для диаграммы процесса.
                Используй нотацию:
                @startuml
                title Название процесса
                |Участник1|
                start
                :действие;
                |Участник2|
                if (условие) then (да)
                  :действие1;
                else (нет)
                  :действие2;
                endif
                stop
                @enduml
                
                Формат ответа: JSON с полем plantuml_code
            """,
            
            "5": """
                Ты - системный аналитик. Опиши API контракты на основе транскрипции.
                
                Для каждого эндпоинта укажи:
                - Метод (GET, POST, PUT, DELETE)
                - URL
                - Описание
                - Параметры
                - Тело запроса (если есть)
                - Ответ
                
                Формат ответа: JSON
            """,
            
            "6": """
                Ты - системный архитектор. Извлеки архитектурные решения из транскрипции.
                
                Для каждого решения укажи:
                - Контекст
                - Само решение
                - Обоснование
                - Последствия
                
                Формат ответа: JSON
            """,
            
            "7": """
                Ты - системный аналитик. Извлеки сущности данных из транскрипции.
                
                Для каждой сущности укажи:
                - Название
                - Атрибуты (с типами данных)
                - Связи с другими сущностями
                
                Формат ответа: JSON
            """,
            
            "8": """
                Ты - системный аналитик. Извлеки риски и ограничения из транскрипции.
                
                Для каждого риска/ограничения укажи:
                - Тип (риск или ограничение)
                - Описание
                - Влияние
                - Возможные меры (для рисков)
                
                Формат ответа: JSON
            """,
            
            "9": custom_query
        }
        
        prompt_template = prompts.get(analysis_type, "Проанализируй транскрипцию и верни результат в формате JSON.")
        
        full_prompt = f"""
        {prompt_template}
        
        ТРАНСКРИПЦИЯ ВСТРЕЧИ:
        {transcript}
        
        ВАЖНО:
        1. Используй только информацию из транскрипции
        2. Ответ должен быть в формате JSON
        3. Не добавляй пояснения вне JSON
        
        ТВОЙ ОТВЕТ:
        """
        
        return full_prompt
    
    def _save_analysis(self, analysis: Dict, transcript_path: str, analysis_type: str) -> Path:
        """Сохраняет результат анализа"""
        # Создаем директорию если её нет
        ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)
        
        # Создаем имя файла
        base_name = Path(transcript_path).stem
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        type_name = self.ANALYSIS_TYPES.get(analysis_type, "analysis").replace(" ", "_")
        filename = f"{type_name}_{base_name}_{timestamp}.json"
        filepath = ANALYSIS_DIR / filename
        
        # Сохраняем
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(analysis, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Анализ сохранен: {filepath}")
        print(f"\n✅ Анализ сохранен: {filepath}")
        return filepath
    
    def _save_plantuml(self, plantuml_code: str, transcript_path: str) -> Optional[Path]:
        """Сохраняет PlantUML код в отдельный файл"""
        if not plantuml_code:
            return None
        
        DIAGRAMS_DIR.mkdir(parents=True, exist_ok=True)
        
        base_name = Path(transcript_path).stem
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"bpmn_{base_name}_{timestamp}.puml"
        filepath = DIAGRAMS_DIR / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(plantuml_code)
        
        logger.info(f"Диаграмма сохранена: {filepath}")
        print(f"\n📊 Диаграмма сохранена: {filepath}")
        return filepath

def analyze_transcript_interactive(transcript_file: Optional[str] = None) -> Tuple[Dict[str, Any], Optional[str]]:
    """
    Интерактивный режим анализа транскрипции
    
    Args:
        transcript_file: путь к файлу с транскрипцией (опционально)
    
    Returns:
        Tuple[результат анализа, путь к файлу]
    """
    try:
        analyzer = AdvancedMeetingAnalyzer()
        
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
        
        # Выбор типа анализа
        print("\n🔍 Типы анализа:")
        for key, desc in analyzer.ANALYSIS_TYPES.items():
            print(f"   {key}. {desc}")
        
        analysis_type = input("\nВыберите тип анализа (1-9): ").strip()
        
        if analysis_type not in analyzer.ANALYSIS_TYPES:
            print("❌ Неверный тип анализа")
            return {}, None
        
        custom_query = ""
        if analysis_type == "9":
            custom_query = input("\nВведите ваш запрос: ").strip()
        
        # Выполняем анализ
        print(f"\n🔄 Выполняю анализ... Это может занять некоторое время.")
        result, output_file = analyzer.analyze_transcript(transcript_file, analysis_type, custom_query)
        
        if output_file:
            print(f"\n✅ Анализ завершен!")
            
            # Показываем краткий результат
            if "analysis" in result:
                preview = result["analysis"][:200] + "..." if len(result["analysis"]) > 200 else result["analysis"]
                print(f"\n📊 Результат: {preview}")
            else:
                print(f"\n📊 Результат сохранен в файл")
            
            return result, output_file
        else:
            print(f"\n❌ Ошибка при анализе")
            return {}, None
            
    except Exception as e:
        logger.error(f"Ошибка при анализе: {e}")
        print(f"\n❌ Ошибка: {e}")
        return {}, None

if __name__ == "__main__":
    analyze_transcript_interactive()