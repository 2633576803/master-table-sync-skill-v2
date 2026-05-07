"""
拆分引擎 - 通用版

作用：将主表按规则拆分为多个子表，保留格式，检测变更。
- 所有参数从外部传入，不硬编码任何业务字段
- 适用于任何表格的拆分场景
"""

import pandas as pd
from pathlib import Path
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, field
import logging

from ..models.rule import SplitConfig, ViewRule
from ..utils.excel_utils import copy_worksheet_with_filter, read_excel_for_analysis
from .version_control import VersionController
from .change_engine import ChangeDetector

logger = logging.getLogger("master_table_sync")


@dataclass
class SplitResult:
    """拆分结果"""
    success: bool
    output_files: List[str] = field(default_factory=list)
    summary: str = ""
    changes: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class SplitEngine:
    """通用拆分引擎"""

    def __init__(self):
        self.vc = VersionController()
        self.detector = ChangeDetector()

    def execute(
        self,
        master_file: str,
        config: SplitConfig,
        output_folder: Optional[str] = None
    ) -> SplitResult:
        """
        执行拆分。

        Args:
            master_file: 主表路径
            config: 拆分规则配置（从 SKILL.md 加载）
            output_folder: 输出文件夹，默认为主表所在目录
        """
        try:
            logger.info(f"开始拆分: {master_file}")

            master_df = read_excel_for_analysis(master_file, config.sheet_name)
            logger.info(f"已读取主表: {len(master_df)} 行, {len(master_df.columns)} 列")

            if config.key_column not in master_df.columns:
                return SplitResult(success=False, error=f"关键列 '{config.key_column}' 不存在")

            old_snapshot = self.detector.load_snapshot(master_file)
            overall_changes = self.detector.compare(old_snapshot, master_df, config.key_column)

            output_path = Path(output_folder) if output_folder else Path(master_file).parent
            output_files = []
            view_changes = {}

            for view in config.views:
                logger.info(f"生成视图: {view.name}")
                output_file = self.vc.generate_filename(view.file_name, output_path)

                filter_col = view.row_filter.get("column") if view.row_filter else None
                filter_val = view.row_filter.get("value") if view.row_filter else None

                try:
                    row_count, _ = copy_worksheet_with_filter(
                        source_path=master_file,
                        target_path=str(output_file),
                        visible_columns=view.visible_columns,
                        row_filter_column=filter_col,
                        row_filter_value=filter_val,
                        sheet_name=config.sheet_name
                    )
                    logger.info(f"  已生成: {output_file.name} ({row_count} 行)")
                except Exception as e:
                    logger.error(f"  生成失败: {e}")
                    continue

                output_files.append(str(output_file))

                # 检测该视图的变更
                if old_snapshot is not None:
                    old_filtered = self._apply_filter(old_snapshot, filter_col, filter_val)
                    new_filtered = self._apply_filter(master_df, filter_col, filter_val)
                    available = [c for c in view.visible_columns if c in new_filtered.columns]
                    changes = self.detector.compare(
                        old_filtered[available] if old_filtered is not None else None,
                        new_filtered[available],
                        config.key_column,
                        view.watch_columns
                    )
                else:
                    changes = self.detector.compare(None, master_df, config.key_column, view.watch_columns)

                if changes.get("has_changes") or changes.get("is_first_run"):
                    view_changes[view.name] = changes

            self.detector.save_snapshot(master_file, master_df)

            report = self._make_report(output_files, overall_changes, view_changes, config.key_column)
            return SplitResult(
                success=True,
                output_files=output_files,
                summary=report,
                changes={"overall": overall_changes, "views": view_changes}
            )

        except Exception as e:
            logger.error(f"拆分失败: {e}")
            return SplitResult(success=False, error=str(e))

    def _apply_filter(self, df: pd.DataFrame, column: Optional[str], value: Optional[str]) -> pd.DataFrame:
        """应用行过滤"""
        if column and value and column in df.columns:
            return df[df[column] == value].copy()
        return df.copy()

    def _make_report(self, files, overall, views, key_column):
        lines = ["=" * 40, "✅ 拆分完成", "=" * 40]
        lines.append(f"\n📁 生成 {len(files)} 个子表:")
        for f in files:
            lines.append(f"   - {Path(f).name}")
        if overall.get("is_first_run"):
            lines.append("\n🎉 首次运行")
        elif not overall.get("has_changes"):
            lines.append("\n✅ 无变更")
        else:
            lines.append(f"\n📋 变更: 新增{len(overall.get('new_rows',[]))} 删除{len(overall.get('deleted_rows',[]))} 修改{len(overall.get('modified_rows',[]))}")
        for name, changes in views.items():
            lines.append("\n" + self.detector.generate_summary(changes, name))
        return "\n".join(lines)