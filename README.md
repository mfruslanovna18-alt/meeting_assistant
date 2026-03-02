# Meeting Assistant 
 
Локальный ассистент для записи и анализа встреч. 
 
## Возможности 
- Запись звука встречи 
- Автоматическая расшифровка (Whisper) 
- Анализ и создание протокола (Gemma3)
- Генерация артефактов 
- Индексация документов (PDF, JSON, TXT, диаграммы)
- Поиск по базе знаний
- Анализ API документации
- Ответы на вопросы по документам
 
## Установка 
  
# Клонировать репозиторий
git clone https://github.com/yourusername/meeting_assistant.git
cd meeting_assistant

# Создать виртуальное окружение
python -m venv venv

# Активировать (Windows)
venv\Scripts\activate

# Установить зависимости
pip install -r requirements.txt

# Установить Ollama (отдельно)
# https://ollama.ai/
ollama pull gemma3:27b
``` 
