"""
合并引擎 - 通用版

作用：将多个表格合并，完全相同的行自动去重，保留第一个文件的格式。
- 去重规则：两行所有列值完全一样才去重
- 适用于任何表格的合并场景（日表→周表→月表→总表）
"""

import pandas as pd
from pathlib import Path
from typing import Optional, List
from dataclasses import dataclass
from datetime import datetime
from openpyxl import load_workbook
import logging

logger = logging.getLogger("master_table_sync")


@dataclass
class MergeResult:
    """合并结果"""
    success: bool
    output_file: str = ""
    total_rows: int = 0
    summary: str = ""
    error: Optional[str] = None


class MergeEngine:
    """通用合并引擎"""

    def execute(
        self,
        source_files: List[str],
        output_file: str,
        merge_type: str = "week"
    ) -> MergeResult:
        try:
            logger.info(f"合并 {len(source_files)} 个文件 → {output_file}")

            output_path = Path(output_file)

            if merge_type == "append" and output_path.exists():
                template_path = output_path
                logger.info(f"模板文件(已有): {template_path.name}")
            else:
                template_path = Path(source_files[0])
                logger.info(f"模板文件(源): {template_path.name}")

            wb_template = load_workbook(template_path)
            ws_template = wb_template.active

            col_names = []
            for cell in ws_template[1]:
                if cell.value:
                    col_names.append(str(cell.value).strip())

            standard_height = 30
            if ws_template.max_row >= 2:
                h = ws_template.row_dimensions[2].height
                if h:
                    standard_height = h

            all_rows = []
            seen_fingerprints = set()

            if merge_type == "append" and output_path.exists():
                self._read_rows(ws_template, col_names, seen_fingerprints, all_rows)
                logger.info(f"已读取已有文件: {output_path.name}")

            for f_path in source_files:
                try:
                    if merge_type == "append" and Path(f_path).resolve() == output_path.resolve():
                        continue
                    wb = load_workbook(f_path)
                    self._read_rows(wb.active, col_names, seen_fingerprints, all_rows)
                    wb.close()
                    logger.info(f"  已读取: {Path(f_path).name}")
                except Exception as e:
                    logger.warning(f"  读取失败: {Path(f_path).name} - {e}")

            logger.info(f"去重后: {len(all_rows)} 行")

            wb_out = load_workbook(template_path)
            ws_out = wb_out.active

            if ws_out.max_row > 1:
                ws_out.delete_rows(2, ws_out.max_row - 1)

            for row_idx, (row_data, row_formats) in enumerate(all_rows, start=2):
                for col_idx, col_name in enumerate(col_names, start=1):
                    if col_name in row_data:
                        cell = ws_out.cell(row=row_idx, column=col_idx)
                        cell.value = row_data[col_name]
                        if col_name in row_formats and row_formats[col_name]:
                            cell.number_format = row_formats[col_name]
                if ws_out.row_dimensions[row_idx].height is None:
                    ws_out.row_dimensions[row_idx].height = standard_height

            output_path.parent.mkdir(parents=True, exist_ok=True)
            wb_out.save(output_path)
            wb_out.close()

            summary = f"合并 {len(source_files)} 个文件 → {len(all_rows)} 行\n输出: {output_file}"
            logger.info(summary)
            return MergeResult(success=True, output_file=output_file, total_rows=len(all_rows), summary=summary)

        except Exception as e:
            logger.error(f"合并失败: {e}")
            return MergeResult(success=False, error=str(e))

    def _read_rows(self, ws, col_names, seen_fingerprints, all_rows):
        """读取数据行，完全匹配去重"""
        for row in ws.iter_rows(min_row=2, values_only=False):
            row_data = {}
            row_formats = {}
            values = []
            for cell in row:
                col_idx = cell.column - 1
                if col_idx < len(col_names):
                    col_name = col_names[col_idx]
                    val = str(cell.value) if cell.value else ""
                    row_data[col_name] = cell.value
                    row_formats[col_name] = cell.number_format
                    values.append(val)
            fingerprint = "|".join(values)
            if fingerprint not in seen_fingerprints:
                seen_fingerprints.add(fingerprint)
                all_rows.append((row_data, row_formats))