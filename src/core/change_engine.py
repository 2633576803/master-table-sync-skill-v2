"""
变更检测引擎 - 通用版

作用：对比新旧数据，识别新增、删除、修改的记录。
- key_column 从外部传入，不硬编码
- watch_columns 从外部传入，不硬编码
- 适用于任何表格的变更检测
"""

import pandas as pd
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
import pickle
import logging

logger = logging.getLogger("master_table_sync")


class ChangeDetector:
    """变更检测器"""

    def __init__(self, snapshot_dir: Optional[Path] = None):
        if snapshot_dir is None:
            from ..config.settings import LOG_DIR
            self.snapshot_dir = LOG_DIR / "snapshots"
        else:
            self.snapshot_dir = snapshot_dir
        self.snapshot_dir.mkdir(parents=True, exist_ok=True)

    def _get_snapshot_path(self, file_path: str) -> Path:
        """根据文件路径生成快照文件名"""
        file_name = Path(file_path).stem
        today = datetime.now().strftime("%Y%m%d")
        return self.snapshot_dir / f"{file_name}_{today}_snapshot.pkl"

    def load_snapshot(self, file_path: str) -> Optional[pd.DataFrame]:
        """加载上一次的快照"""
        snapshot_path = self._get_snapshot_path(file_path)
        if not snapshot_path.exists():
            logger.info("无历史快照")
            return None
        try:
            with open(snapshot_path, 'rb') as f:
                df = pickle.load(f)
            logger.info(f"已加载快照: {len(df)} 行")
            return df
        except Exception as e:
            logger.warning(f"加载快照失败: {e}")
            return None

    def save_snapshot(self, file_path: str, df: pd.DataFrame) -> None:
        """保存当前快照"""
        snapshot_path = self._get_snapshot_path(file_path)
        try:
            with open(snapshot_path, 'wb') as f:
                pickle.dump(df, f)
            logger.info(f"已保存快照: {len(df)} 行")
        except Exception as e:
            logger.error(f"保存快照失败: {e}")

    def compare(
        self,
        old_df: Optional[pd.DataFrame],
        new_df: pd.DataFrame,
        key_column: str,
        watch_columns: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        对比新旧数据，检测变更。
        
        Args:
            old_df: 旧数据，None 表示首次运行
            new_df: 新数据
            key_column: 唯一标识列（外部传入，不硬编码）
            watch_columns: 重点关注列（外部传入，不硬编码）
        """
        if old_df is None:
            return {
                "has_changes": True,
                "is_first_run": True,
                "new_rows": new_df[key_column].tolist() if key_column in new_df.columns else [],
                "deleted_rows": [],
                "modified_rows": []
            }

        if key_column not in old_df.columns or key_column not in new_df.columns:
            return {
                "has_changes": False, "is_first_run": False,
                "error": f"关键列 '{key_column}' 不存在",
                "new_rows": [], "deleted_rows": [], "modified_rows": []
            }

        old_dict = old_df.set_index(key_column).to_dict('index')
        new_dict = new_df.set_index(key_column).to_dict('index')

        result = {
            "has_changes": False, "is_first_run": False,
            "new_rows": [], "deleted_rows": [], "modified_rows": []
        }

        all_keys = set(old_dict.keys()) | set(new_dict.keys())
        for key in all_keys:
            if key not in old_dict:
                result["new_rows"].append(str(key))
                result["has_changes"] = True
            elif key not in new_dict:
                result["deleted_rows"].append(str(key))
                result["has_changes"] = True
            else:
                changed = []
                for field in new_dict[key]:
                    old_val = old_dict[key].get(field)
                    new_val = new_dict[key].get(field)
                    if pd.isna(old_val) and pd.isna(new_val):
                        continue
                    if str(old_val) != str(new_val):
                        if watch_columns is None or field in watch_columns:
                            changed.append({
                                "field": field,
                                "old": None if pd.isna(old_val) else old_val,
                                "new": None if pd.isna(new_val) else new_val
                            })
                if changed:
                    result["modified_rows"].append({"key": str(key), "changes": changed})
                    result["has_changes"] = True

        logger.info(f"变更检测: 新增{len(result['new_rows'])} 删除{len(result['deleted_rows'])} 修改{len(result['modified_rows'])}")
        return result

    def generate_summary(self, changes: Dict[str, Any], view_name: str = "") -> str:
        """生成人类可读的变更摘要"""
        if changes.get("is_first_run"):
            return f"【{view_name}】首次运行，共 {len(changes.get('new_rows', []))} 条记录"
        if not changes.get("has_changes"):
            return f"【{view_name}】无变更"
        lines = [f"【{view_name}】"]
        if changes.get("new_rows"):
            lines.append(f"  ➕ 新增 {len(changes['new_rows'])} 条")
        if changes.get("deleted_rows"):
            lines.append(f"  ➖ 删除 {len(changes['deleted_rows'])} 条")
        if changes.get("modified_rows"):
            lines.append(f"  ✏️ 修改 {len(changes['modified_rows'])} 条")
        return "\n".join(lines)