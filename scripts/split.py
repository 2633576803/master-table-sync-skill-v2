"""
拆分主表脚本 - 供 AI 直接调用
用法: python scripts/split.py 主表路径 [输出目录]
"""

import sys
import yaml
import logging
from pathlib import Path

logging.disable(logging.CRITICAL)

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.split_engine import SplitEngine
from src.models.rule import SplitConfig


def load_config():
    """从 SKILL.md frontmatter 加载配置"""
    skill_path = Path(__file__).parent.parent / "SKILL.md"
    content = skill_path.read_text(encoding="utf-8")
    parts = content.split("---")
    if len(parts) >= 3:
        frontmatter = yaml.safe_load(parts[1])
        return frontmatter.get("config", {})
    raise ValueError("SKILL.md 中未找到配置")


def main():
    if len(sys.argv) < 2:
        print("用法: python scripts/split.py 主表路径 [输出目录]")
        sys.exit(1)

    master_file = sys.argv[1]
    output_folder = sys.argv[2] if len(sys.argv) > 2 else str(Path(master_file).parent)

    if not Path(master_file).exists():
        print(f"错误：文件不存在 - {master_file}")
        sys.exit(1)

    config_dict = load_config()
    config = SplitConfig(**config_dict)

    engine = SplitEngine()
    result = engine.execute(master_file, config, output_folder)

    # 结果写入项目根目录（Cline 自动可读）
    result_path = Path(__file__).parent.parent / "_split_result.txt"
    lines = []
    if result.success:
        lines.append(result.summary)
        lines.append("\n生成文件:")
        for f in result.output_files:
            lines.append(f"  - {Path(f).name}")
    else:
        lines.append(f"拆分失败: {result.error}")

    result_path.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()