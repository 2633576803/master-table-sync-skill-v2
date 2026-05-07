"""
全局配置 - 通用版
"""

import logging
import sys
from pathlib import Path
from datetime import datetime

# 项目根目录（向上三级：config -> src -> 根目录）
PROJECT_ROOT = Path(__file__).parent.parent.parent

# 日志目录
LOG_DIR = PROJECT_ROOT / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

# SKILL.md 路径
SKILL_MD_PATH = PROJECT_ROOT / "SKILL.md"


def setup_logger(name: str = "master_table_sync", level: str = "INFO") -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper()))

    if logger.handlers:
        return logger

    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.INFO)
    ch.setFormatter(logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(message)s', datefmt='%H:%M:%S'
    ))
    logger.addHandler(ch)

    fh = logging.FileHandler(
        LOG_DIR / f"skill_{datetime.now().strftime('%Y-%m-%d')}.log",
        encoding='utf-8'
    )
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(name)s:%(funcName)s:%(lineno)d | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    ))
    logger.addHandler(fh)

    return logger


logger = setup_logger()