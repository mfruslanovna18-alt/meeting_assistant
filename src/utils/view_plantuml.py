"""
Утилита для просмотра PlantUML диаграмм
"""

import subprocess
import webbrowser
from pathlib import Path
import urllib.parse

def view_plantuml(plantuml_file: Path):
    """Открыть PlantUML диаграмму в браузере"""
    
    if not plantuml_file.exists():
        print(f"❌ Файл не найден: {plantuml_file}")
        return
    
    # Читаем код
    with open(plantuml_file, 'r', encoding='utf-8') as f:
        code = f.read()
    
    # Кодируем для URL
    encoded = urllib.parse.quote(code)
    
    # Формируем URL для онлайн-редактора
    url = f"https://www.plantuml.com/plantuml/uml/{encoded}"
    
    print(f"🌐 Открываю в браузере: {url}")
    webbrowser.open(url)

def find_bpmn_files():
    """Найти все сгенерированные BPMN файлы"""
    diagrams_dir = Path("protocols/analysis/diagrams")
    if not diagrams_dir.exists():
        print("📂 Нет сохраненных диаграмм")
        return []
    
    bpmn_files = list(diagrams_dir.glob("*.puml"))
    
    if not bpmn_files:
        print("📂 Нет PlantUML файлов")
        return []
    
    print("\n📊 Доступные диаграммы:")
    for i, file in enumerate(bpmn_files, 1):
        size = file.stat().st_size / 1024
        modified = file.stat().st_mtime
        from datetime import datetime
        mod_time = datetime.fromtimestamp(modified).strftime("%Y-%m-%d %H:%M")
        print(f"   {i}. {file.name} ({size:.1f} КБ, {mod_time})")
    
    return bpmn_files

if __name__ == "__main__":
    files = find_bpmn_files()
    if files:
        choice = int(input("\nВыберите номер диаграммы: ")) - 1
        if 0 <= choice < len(files):
            view_plantuml(files[choice])