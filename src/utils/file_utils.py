"""
Утилиты для работы с файлами
"""

from pathlib import Path
from datetime import datetime
from typing import List, Optional
import os

# Цвета для консоли (если нужны)
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    RESET = '\033[0m'

def select_file(files: List[Path], file_type: str = "файл", show_size: bool = True) -> Optional[Path]:
    """
    Позволяет пользователю выбрать файл из списка
    
    Args:
        files: список файлов
        file_type: тип файла для отображения
        show_size: показывать размер файла
    
    Returns:
        выбранный файл или None
    """
    if not files:
        print(f"{Colors.YELLOW}Нет доступных файлов{Colors.RESET}")
        return None
    
    print(f"\n{Colors.CYAN}Доступные {file_type}:{Colors.RESET}")
    for i, file in enumerate(files, 1):
        size_info = ""
        if show_size:
            size = file.stat().st_size / (1024 * 1024)  # в MB
            modified = datetime.fromtimestamp(file.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
            size_info = f" ({size:.1f} МБ, {modified})"
        
        # Определяем иконку
        icon = "📄"
        if file.suffix.lower() == '.wav':
            icon = "🎤"
        elif file.suffix.lower() == '.txt':
            icon = "📝"
        elif file.suffix.lower() in ['.md', '.json']:
            icon = "📋"
        
        print(f"   {Colors.GREEN}{i:2}.{Colors.RESET} {icon} {file.name}{size_info}")
    
    try:
        choice = input(f"\n{Colors.YELLOW}Выберите номер {file_type} (Enter для возврата): {Colors.RESET}").strip()
        if not choice:
            return None
        choice = int(choice)
        if 1 <= choice <= len(files):
            return files[choice - 1]
        else:
            print(f"{Colors.RED}Неверный номер. Введите число от 1 до {len(files)}{Colors.RESET}")
            return None
    except ValueError:
        print(f"{Colors.RED}Введите число{Colors.RESET}")
        return None

def get_file_size_str(file_path: Path) -> str:
    """Возвращает строку с размером файла"""
    size = file_path.stat().st_size
    if size < 1024:
        return f"{size} B"
    elif size < 1024 * 1024:
        return f"{size/1024:.1f} KB"
    else:
        return f"{size/(1024*1024):.1f} MB"

def ensure_directory(directory: Path) -> None:
    """Создает директорию если её нет"""
    directory.mkdir(parents=True, exist_ok=True)

def list_files(directory: Path, pattern: str = "*") -> List[Path]:
    """Возвращает список файлов в директории"""
    return sorted(directory.glob(pattern), key=lambda x: x.stat().st_mtime, reverse=True)