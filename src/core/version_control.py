"""
版本控制器 - Daily 策略

作用：生成带日期版本的文件名，同一天内覆盖，每天保留一个最新版本。
与业务完全无关，任何需要版本化文件名的场景都可复用。
"""

from pathlib import Path
from datetime import datetime
import logging

logger = logging.getLogger("master_table_sync")


class VersionController:
    """版本管理器"""

    def __init__(self, strategy: str = "daily"):
        self.strategy = strategy

    def generate_filename(self, base_name: str, folder: Path) -> Path:
        """生成带日期后缀的文件名"""
        folder.mkdir(parents=True, exist_ok=True)
        clean_name = base_name.replace(".xlsx", "").replace(".xls", "").strip()

        if self.strategy == "daily":
            timestamp = datetime.now().strftime("%Y%m%d")
            filename = f"{clean_name}_{timestamp}.xlsx"
        elif self.strategy == "timestamp":
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{clean_name}_{timestamp}.xlsx"
        else:
            filename = f"{clean_name}.xlsx"

        file_path = folder / filename

        if self.strategy == "daily" and file_path.exists():
            logger.info(f"今日版本已存在，将覆盖: {file_path.name}")

        return file_path