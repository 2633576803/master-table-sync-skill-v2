"""
文件操作工具
"""

from pathlib import Path
from datetime import datetime
from typing import List


def generate_versioned_filename(
    base_name: str,
    folder: Path,
    strategy: str = "daily"
) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    clean_name = base_name.replace(".xlsx", "").replace(".xls", "").strip()

    if strategy == "daily":
        timestamp = datetime.now().strftime("%Y%m%d")
    elif strategy == "timestamp":
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    else:
        timestamp = ""

    filename = f"{clean_name}_{timestamp}.xlsx" if timestamp else f"{clean_name}.xlsx"
    file_path = folder / filename

    counter = 1
    while file_path.exists() and strategy != "overwrite":
        filename = f"{clean_name}_{timestamp}_{counter:02d}.xlsx"
        file_path = folder / filename
        counter += 1

    return file_path


def find_files(folder: str, pattern: str = "*.xlsx") -> List[Path]:
    folder_path = Path(folder)
    if not folder_path.exists():
        return []
    files = list(folder_path.glob(pattern))
    return sorted(files, key=lambda x: x.stat().st_mtime)