#!/usr/bin/env python3
"""
Запуск Meeting Assistant из корневой папки
"""

import os
import sys
from pathlib import Path

# Добавляем текущую папку в путь Python
project_root = Path(__file__).parent.absolute()
sys.path.insert(0, str(project_root))

print("=" * 60)
print("🚀 Meeting Assistant - Запуск")
print("=" * 60)
print(f"📁 Рабочая папка: {project_root}")
print(f"📁 Python путь: {sys.path[0]}")
print("=" * 60)

# Импортируем и запускаем main
try:
    from src.main import main
    print("✅ Модули загружены успешно")
    print("=" * 60)
    main()
except ImportError as e:
    print(f"❌ Ошибка импорта: {e}")
    print("\n🔍 Проверьте структуру папок:")
    print("   - Должна быть папка src/")
    print("   - В src/ должен быть файл main.py")
    print("   - В src/ должны быть папки audio/, processing/, utils/")
    print(f"\nТекущая структура:")
    os.system('dir')