"""
通用 HTTP API 服务

提供标准的 REST API，供 AI 通过 HTTP 调用。
配置从 SKILL.md 的 frontmatter 中加载。
启动: python src/http_server.py
"""

import re
import yaml
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List
from pathlib import Path
from datetime import datetime
import logging

from src.core.split_engine import SplitEngine
from src.core.merge_engine import MergeEngine
from src.models.rule import SplitConfig
from src.utils.excel_utils import get_excel_columns

logger = logging.getLogger("master_table_sync")


# ========== 从 SKILL.md 的 frontmatter 加载配置 ==========

def load_config_from_skill_md() -> dict:
    """从 SKILL.md 的 frontmatter 中提取 config 部分"""
    skill_path = Path(__file__).parent.parent / "SKILL.md"
    with open(skill_path, 'r', encoding='utf-8') as f:
        content = f.read()
    # 提取 frontmatter（两个 --- 之间的内容）
    match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
    if match:
        frontmatter = yaml.safe_load(match.group(1))
        return frontmatter.get("config", {})
    raise ValueError("SKILL.md 中未找到 frontmatter 配置")


# ========== 请求/响应模型 ==========

class SplitRequest(BaseModel):
    master_file: str = Field(..., description="主表路径")
    output_folder: Optional[str] = Field(None, description="输出文件夹")


class MergeRequest(BaseModel):
    source_files: List[str] = Field(..., description="源文件路径列表")
    output_file: Optional[str] = Field(None, description="输出文件路径")
    merge_type: str = Field("week", description="合并类型: week/month/total/append")
    key_column: Optional[str] = Field(None, description="去重依据列，默认从配置读取")


class APIResponse(BaseModel):
    success: bool
    data: Optional[dict] = None
    summary: Optional[str] = None
    error: Optional[str] = None


# ========== FastAPI 应用 ==========

app = FastAPI(title="Master Table Sync API", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

split_engine = SplitEngine()
merge_engine = MergeEngine()


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/api/split")
async def split(req: SplitRequest):
    """拆分主表"""
    try:
        master_path = Path(req.master_file)
        if not master_path.exists():
            return APIResponse(success=False, error=f"文件不存在: {req.master_file}")

        # 从 SKILL.md frontmatter 加载配置
        config_dict = load_config_from_skill_md()
        config = SplitConfig(**config_dict)

        output_folder = (
            str(Path(req.output_folder)) if req.output_folder
            else str(master_path.parent)
        )
        result = split_engine.execute(str(master_path), config, output_folder)

        # 生成变更提醒
        if result.success and result.changes:
            today = datetime.now().strftime("%Y%m%d")
            changelog_path = Path(output_folder) / f"变更提醒_{today}.txt"
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            lines = [f"【{now}】", "-" * 40]
            overall = result.changes.get("overall", {})
            if overall.get("is_first_run"):
                lines.append("首次运行")
            elif overall.get("has_changes"):
                lines.append(
                    f"新增 {len(overall.get('new_rows', []))} "
                    f"删除 {len(overall.get('deleted_rows', []))} "
                    f"修改 {len(overall.get('modified_rows', []))}"
                )
            lines.append("")
            with open(changelog_path, "a", encoding="utf-8") as f:
                f.write("\n".join(lines))

        return APIResponse(
            success=result.success,
            data={
                "output_files": result.output_files,
                "changes": result.changes,
            },
            summary=result.summary,
            error=result.error,
        )
    except Exception as e:
        return APIResponse(success=False, error=str(e))


@app.post("/api/merge")
async def merge(req: MergeRequest):
    """合并表格"""
    try:
        # 验证源文件
        for f in req.source_files:
            if not Path(f).exists():
                return APIResponse(success=False, error=f"文件不存在: {f}")

        # 确定输出文件
        output = req.output_file
        if not output:
            now = datetime.now()
            folder = Path(req.source_files[0]).parent
            if req.merge_type == "week":
                week = now.isocalendar()[1]
                output = str(
                    folder / f"周表_{now.year}年第{week}周.xlsx"
                )
            elif req.merge_type == "month":
                output = str(
                    folder / f"月表_{now.year}年{now.month}月.xlsx"
                )
            elif req.merge_type == "total":
                output = str(folder / f"总表_{now.year}年.xlsx")
            else:
                output = str(
                    folder / f"合并结果_{now.strftime('%Y%m%d')}.xlsx"
                )

        # 关键列：优先请求参数，否则从配置读取
        key_col = req.key_column
        if not key_col:
            config_dict = load_config_from_skill_md()
            key_col = config_dict.get("key_column", "任务编号")

        result = merge_engine.execute(
            req.source_files, output, key_col, req.merge_type
        )

        return APIResponse(
            success=result.success,
            data={
                "output_file": result.output_file,
                "total_rows": result.total_rows,
            },
            summary=result.summary,
            error=result.error,
        )
    except Exception as e:
        return APIResponse(success=False, error=str(e))


def run_server(host="127.0.0.1", port=8765):
    import uvicorn
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    run_server()