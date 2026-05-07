"""
合并表格脚本 - 供 AI 直接调用
用法: python scripts/merge.py 文件1 文件2 [--type week|month|total|append] [--output 输出路径]
"""

import sys
import yaml
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.merge_engine import MergeEngine


def main():
    if len(sys.argv) < 3:
        print("用法: python scripts/merge.py 文件1 文件2 [文件3...] [--type week|month|total|append] [--output 输出路径]")
        sys.exit(1)

    files = []
    merge_type = "week"
    output = None

    i = 1
    while i < len(sys.argv):
        arg = sys.argv[i]
        if arg == "--type" and i + 1 < len(sys.argv):
            merge_type = sys.argv[i + 1]
            i += 2
        elif arg == "--output" and i + 1 < len(sys.argv):
            output = sys.argv[i + 1]
            i += 2
        else:
            files.append(arg)
            i += 1

    for f in files:
        if not Path(f).exists():
            print(f"错误：文件不存在 - {f}")
            sys.exit(1)

    engine = MergeEngine()

    if not output:
        folder = Path(files[0]).parent
        now = datetime.now()
        if merge_type == "week":
            week = now.isocalendar()[1]
            output = str(folder / f"周表_{now.year}年第{week}周.xlsx")
        elif merge_type == "month":
            output = str(folder / f"月表_{now.year}年{now.month}月.xlsx")
        elif merge_type == "total":
            output = str(folder / f"总表_{now.year}年.xlsx")
        else:
            output = str(folder / f"合并结果_{now.strftime('%Y%m%d')}.xlsx")

    result = engine.execute(files, output, merge_type)

    if result.success:
        print(result.summary)
    else:
        print(f"合并失败: {result.error}")
        sys.exit(1)


if __name__ == "__main__":
    main()