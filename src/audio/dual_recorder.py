"""
Модуль для DUAL-записи с экспортом нужных функций
"""

from .multi_recorder import SmartDualRecorder

def record_meeting_dual():
    """Функция для вызова из main.py"""
    recorder = SmartDualRecorder()
    return recorder.run_interactive()

def record_meeting_smart():
    """Алиас для той же функции"""
    return record_meeting_dual()