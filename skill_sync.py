#!/usr/bin/env python3
"""skill-sync — 用私有 git 仓库,把你的 Agent Skills 同步到所有 agent、所有电脑。

Agent Skills 是开放标准:同一份 SKILL.md 在 opencode / Claude Code / Codex /
Gemini 等工具里都通用,唯一的差别只是"安装目录"。本工具让你在一个私有 git
仓库里管理 skills,并一键链接到所有 agent 的目录。

用法:
  python skill_sync.py install [--copy]   把当前目录的 skills 链接到所有 agent
  python skill_sync.py pull               拉取最新代码 + 重新链接
  python skill_sync.py push -m "消息"     提交并推送本地改动
  python skill_sync.py status             查看各 agent 目录的链接状态
  python skill_sync.py list-agents        列出支持的 agent 与目录

说明:在哪个目录运行,就同步哪个目录下的 skills/(每个含 SKILL.md 的文件夹)。
该目录应是一个 git 仓库(私有),作为唯一真相源。工具本身是独立脚本,
可放任意位置,通过 PATH 或别名调用,无需随仓库一起复制。
"""

import argparse
import ctypes
import os
import shutil
import subprocess
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------

ROOT = Path.cwd()  # 工具在哪个目录运行,就同步哪个目录下的 skills/ 与 git 仓库
SKILLS = ROOT / "skills"

# agent 名称 -> skills 安装目录(全平台可用,~ 指用户主目录)
AGENTS = {
    "opencode": "~/.config/opencode/skills",
    "claude": "~/.claude/skills",
    "codex": "~/.codex/skills",
    "gemini": "~/.gemini/antigravity/skills",
}

REPARSE_POINT = 0x400  # Windows 目录链接属性 FILE_ATTRIBUTE_REPARSE_POINT

# ---------------------------------------------------------------------------
# 目录链接工具:Windows 用 junction,其他平台用 symlink
# ---------------------------------------------------------------------------


def is_link(path: Path) -> bool:
    """判断 path 是否为目录链接(symlink 或 Windows junction)。"""
    if path.is_symlink():
        return True
    if sys.platform == "win32":
        attrs = ctypes.windll.kernel32.GetFileAttributesW(str(path))
        return attrs != -1 and bool(attrs & REPARSE_POINT)
    return False


def make_link(link: Path, target: Path) -> None:
    """创建目录链接 link -> target。"""
    link.parent.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":
        result = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(target)],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip())
    else:
        link.symlink_to(target, target_is_directory=True)


def remove_link(link: Path) -> None:
    """删除目录链接本身,不触碰目标内容。"""
    try:
        link.unlink()
    except OSError:
        os.rmdir(link)


# ---------------------------------------------------------------------------
# 核心逻辑
# ---------------------------------------------------------------------------


def agent_skill_dirs():
    """逐个产出 (agent 名称, skills 目录路径)。"""
    for agent, path in AGENTS.items():
        yield agent, Path(os.path.expanduser(path))


def skill_dirs() -> list[Path]:
    """仓库里所有含 SKILL.md 的 skill 文件夹。"""
    if not SKILLS.is_dir():
        sys.exit(f"[!] 未找到 skills 目录: {SKILLS}")
    return sorted(
        p for p in SKILLS.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()
    )


def install(copy_mode: bool = False) -> None:
    """把仓库里的 skills 链接(或复制)到所有 agent 目录。"""
    for agent, agent_dir in agent_skill_dirs():
        agent_dir.mkdir(parents=True, exist_ok=True)
        for src in skill_dirs():
            install_one(agent, agent_dir, src, copy_mode)


def install_one(agent: str, agent_dir: Path, src: Path, copy_mode: bool) -> None:
    """把单个 skill 装进某个 agent 目录。"""
    dst = agent_dir / src.name
    target = src.resolve()

    if copy_mode:
        replace(dst, src)
        shutil.copytree(src, dst)
        print(f"[copy] {agent:<9} <- {src.name}")
        return

    if is_link(dst) and dst.resolve() == target:
        print(f"[ok]   {agent:<9} -> {src.name}")
        return
    if dst.exists() and not is_link(dst):
        print(f"[skip] {agent:<9} -> {src.name} 已存在且非链接,用 --copy 覆盖")
        return
    if is_link(dst):
        remove_link(dst)
    make_link(dst, target)
    print(f"[link] {agent:<9} -> {src.name}")


def replace(dst: Path, src: Path) -> None:
    """删除 dst 的旧内容(链接或文件夹),准备从 src 复制。"""
    if not dst.exists():
        return
    if is_link(dst):
        remove_link(dst)
    elif dst.is_dir():
        shutil.rmtree(dst)
    else:
        dst.unlink()


def status() -> None:
    """打印所有 agent 目录里每个 skill 的链接状态。"""
    print(f"仓库: {ROOT}\n")
    for agent, agent_dir in agent_skill_dirs():
        print(f"[{agent}]")
        if not agent_dir.exists():
            print("  (目录不存在,先运行 install)\n")
            continue
        entries = sorted(p for p in agent_dir.iterdir() if p.is_dir() or is_link(p))
        for entry in entries:
            linked = is_link(entry) and entry.resolve() == (SKILLS / entry.name).resolve()
            line = f"  {entry.name:<34} -> 仓库(OK)" if linked else f"  {entry.name:<34} 未同步/真实文件夹"
            print(line)
        print()


def list_agents() -> None:
    """打印每个 agent 的 skills 目录及存在状态。"""
    for agent, agent_dir in agent_skill_dirs():
        state = "已存在" if agent_dir.exists() else "不存在"
        print(f"  {agent:<9} {agent_dir}  ({state})")


# ---------------------------------------------------------------------------
# git 封装
# ---------------------------------------------------------------------------


def git(*args: str) -> None:
    """在仓库根目录执行 git 命令,失败即退出。"""
    result = subprocess.run(["git", *args], cwd=ROOT)
    if result.returncode != 0:
        sys.exit(f"git {' '.join(args)} 失败")


def pull(copy_mode: bool = False) -> None:
    """拉取远程最新改动并重新链接。"""
    git("pull", "--ff-only")
    install(copy_mode)


def push(message: str) -> None:
    """提交本地改动并推送到远程。"""
    git("add", "-A")
    git("commit", "-m", message)
    git("push")


# ---------------------------------------------------------------------------
# 入口
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="skill_sync.py",
        description="把仓库里的 Agent Skills 同步到 opencode / Claude Code / Codex / Gemini",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("install", help="把 skills 链接到所有 agent 目录")
    p.add_argument("--copy", action="store_true", help="用复制代替链接")
    p.set_defaults(func=lambda args: install(args.copy))

    p = sub.add_parser("pull", help="git pull 最新代码 + 重新链接")
    p.add_argument("--copy", action="store_true", help="用复制代替链接")
    p.set_defaults(func=lambda args: pull(args.copy))

    p = sub.add_parser("push", help="提交并推送本地改动")
    p.add_argument("-m", "--message", required=True, help="提交信息")
    p.set_defaults(func=lambda args: push(args.message))

    sub.add_parser("status", help="查看各 agent 目录链接状态").set_defaults(
        func=lambda args: status()
    )
    sub.add_parser("list-agents", help="列出支持的 agent 与目录").set_defaults(
        func=lambda args: list_agents()
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
