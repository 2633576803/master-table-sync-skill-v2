"""
核心引擎模块导出

统一导出所有引擎类，外部只需 from src.core import xxx 即可使用。
"""

from .version_control import VersionController
from .change_engine import ChangeDetector
from .split_engine import SplitEngine, SplitResult
from .merge_engine import MergeEngine, MergeResult