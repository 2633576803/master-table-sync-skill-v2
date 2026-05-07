"""
Excel 格式保留工具
"""

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from pathlib import Path
from typing import List, Optional, Dict, Tuple
import pandas as pd
import logging

logger = logging.getLogger("master_table_sync")


def copy_worksheet_with_filter(
    source_path: str,
    target_path: str,
    visible_columns: List[str],
    row_filter_column: Optional[str] = None,
    row_filter_value: Optional[str] = None,
    sheet_name: str = "Sheet1"
) -> Tuple[int, Dict]:
    logger.info(f"开始复制工作表（保留格式）")

    wb = load_workbook(source_path)
    ws_source = wb[sheet_name] if sheet_name != "Sheet1" else wb.active

    col_name_to_idx: Dict[str, int] = {}
    for col_idx, cell in enumerate(ws_source[1], start=1):
        if cell.value:
            col_name_to_idx[str(cell.value).strip()] = col_idx

    keep_col_indices: List[int] = []
    missing_columns: List[str] = []

    for col_name in visible_columns:
        col_name = col_name.strip()
        if col_name in col_name_to_idx:
            keep_col_indices.append(col_name_to_idx[col_name])
        else:
            missing_columns.append(col_name)

    if missing_columns:
        logger.warning(f"以下列不存在: {missing_columns}")

    if not keep_col_indices:
        raise ValueError("没有找到任何匹配的列")

    filter_col_idx = None
    if row_filter_column:
        filter_col_idx = col_name_to_idx.get(row_filter_column.strip())

    wb_new = load_workbook(source_path)
    ws_new = wb_new.active
    ws_new.title = ws_source.title
    ws_new.delete_rows(1, ws_new.max_row)

    for new_col_idx, old_col_idx in enumerate(keep_col_indices, start=1):
        old_col = get_column_letter(old_col_idx)
        new_col = get_column_letter(new_col_idx)
        if ws_source.column_dimensions[old_col].width:
            ws_new.column_dimensions[new_col].width = ws_source.column_dimensions[old_col].width

    new_row_idx = 1
    copied_rows = 0
    row_mapping: Dict[int, int] = {}

    for old_row_idx in range(1, ws_source.max_row + 1):
        keep_row = True
        if filter_col_idx and old_row_idx > 1:
            cell_value = ws_source.cell(row=old_row_idx, column=filter_col_idx).value
            if str(cell_value) != str(row_filter_value):
                keep_row = False

        if not keep_row:
            continue

        row_mapping[old_row_idx] = new_row_idx

        if ws_source.row_dimensions[old_row_idx].height:
            ws_new.row_dimensions[new_row_idx].height = ws_source.row_dimensions[old_row_idx].height

        for new_col_idx, old_col_idx in enumerate(keep_col_indices, start=1):
            old_cell = ws_source.cell(row=old_row_idx, column=old_col_idx)
            new_cell = ws_new.cell(row=new_row_idx, column=new_col_idx)
            new_cell.value = old_cell.value

            if old_cell.has_style:
                if old_cell.font:
                    new_cell.font = old_cell.font.copy()
                if old_cell.fill:
                    new_cell.fill = old_cell.fill.copy()
                if old_cell.border:
                    new_cell.border = old_cell.border.copy()
                if old_cell.alignment:
                    new_cell.alignment = old_cell.alignment.copy()
                new_cell.number_format = old_cell.number_format

        new_row_idx += 1
        copied_rows += 1

    merged_copied = 0
    for merged_range in ws_source.merged_cells.ranges:
        if merged_range.min_col not in keep_col_indices:
            continue
        if merged_range.min_row not in row_mapping:
            continue
        new_min_col = keep_col_indices.index(merged_range.min_col) + 1
        new_max_col = new_min_col + (merged_range.max_col - merged_range.min_col)
        new_min_row = row_mapping[merged_range.min_row]
        new_max_row = row_mapping.get(merged_range.max_row, new_min_row + (merged_range.max_row - merged_range.min_row))
        try:
            ws_new.merge_cells(start_row=new_min_row, start_column=new_min_col, end_row=new_max_row, end_column=new_max_col)
            merged_copied += 1
        except:
            pass

    Path(target_path).parent.mkdir(parents=True, exist_ok=True)
    wb_new.save(target_path)
    wb.close()
    wb_new.close()

    stats = {"copied_rows": copied_rows, "kept_columns": len(keep_col_indices), "missing_columns": missing_columns, "merged_copied": merged_copied}
    logger.info(f"复制完成: {copied_rows} 行, {len(keep_col_indices)} 列")
    return copied_rows, stats


def read_excel_for_analysis(file_path: str, sheet_name: str = "Sheet1") -> pd.DataFrame:
    return pd.read_excel(file_path, sheet_name=sheet_name)


def get_excel_columns(file_path: str, sheet_name: str = "Sheet1") -> List[str]:
    wb = load_workbook(file_path)
    ws = wb[sheet_name] if sheet_name != "Sheet1" else wb.active
    columns = []
    for cell in ws[1]:
        if cell.value:
            columns.append(str(cell.value).strip())
    wb.close()
    return columns