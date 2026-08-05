#!/usr/bin/env python3
"""agent-brain-sync — 把你的 skill 同步到所有 agent,并存/取你自己的 skill 仓库。

Agent Skills 是开放标准:同一份 SKILL.md 在 opencode / Claude Code / Codex /
Gemini 等工具里都通用,唯一差别是安装目录。本工具把这些目录链接到你的本地
skills 文件夹(git 私有仓库),并负责上传/拉取,做到跨电脑、跨工具同步。

用法(在技能仓库目录里运行):
  agent-brain-sync repo <url>     一次性设置你的 skill 仓库
  agent-brain-sync push -m "消息"  同步到所有 agent 并上传到仓库
  agent-brain-sync pull           从仓库拉取最新并重新同步到所有 agent

说明:在哪个目录运行,就同步哪个目录下的 skills/。该目录应初始化为 git 仓库。
设置 SKILL_SYNC_BASE 环境变量可重定向 agent 目录(主要用于测试)。
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

CONFIG = Path(os.environ.get("AGENT_BRAIN_SYNC_CONFIG", os.path.expanduser("~/.agent-brain-sync.json")))
ROOT = Path.cwd()
SKILLS = ROOT / "skills"

BASE = Path(os.environ.get("SKILL_SYNC_BASE", os.path.expanduser("~")))
AGENTS = {  # agent -> skills 安装目录
    "opencode": BASE / ".config/opencode/skills",
    "claude": BASE / ".claude/skills",
    "codex": BASE / ".codex/skills",
    "gemini": BASE / ".gemini/antigravity/skills",
}


def load_root() -> None:
    """Use the configured shared repository, independent of the current directory."""
    global ROOT, SKILLS
    if CONFIG.is_file():
        try:
            ROOT = Path(json.loads(CONFIG.read_text(encoding="utf-8"))["repo"]).expanduser().resolve()
            SKILLS = ROOT / "skills"
        except (OSError, KeyError, TypeError, json.JSONDecodeError):
            sys.exit(f"[!] 配置文件无效: {CONFIG}")


def save_root(root: Path) -> None:
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps({"repo": str(root.resolve())}, ensure_ascii=False, indent=2), encoding="utf-8")


def collect_agent_skills() -> None:
    """Copy skills created directly in an agent directory into the shared repository."""
    SKILLS.mkdir(parents=True, exist_ok=True)
    shared = SKILLS.resolve()
    for agent_dir in AGENTS.values():
        if not agent_dir.is_dir():
            continue
        for src in agent_dir.iterdir():
            if not (src.is_dir() or is_link(src)) or not (src / "SKILL.md").is_file():
                continue
            if is_link(src) and src.resolve().parent == shared:
                continue
            dst = SKILLS / src.name
            if dst.exists() and dst.resolve() == src.resolve():
                continue
            if dst.exists():
                print(f"[skip] 共享目录已有技能: {src.name}")
                continue
            shutil.copytree(src, dst, symlinks=True)
            print(f"[collect] {src.name} <- {src}")


# ------------------------------------------------------------ git 封装
def git(*args: str, check: bool = True, out: bool = False) -> str | None:
    """运行 git,check=True 时失败即退出;out=True 时返回标准输出。"""
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=out, text=out)
    if check and r.returncode != 0:
        err = r.stderr.strip() if out else ""
        sys.exit(f"[!] git {' '.join(args)} 失败 {err}")
    return r.stdout.strip() if out and r.returncode == 0 else None


def has_origin() -> bool:
    return any(l.startswith("origin") for l in (git("remote", out=True) or "").splitlines())


def require_repo() -> None:
    if not (ROOT / ".git").exists():
        sys.exit("[!] 当前目录不是 git 仓库,先运行: agent-brain-sync repo <你的仓库地址>")
    if not has_origin():
        sys.exit("[!] 未设置仓库,先运行: agent-brain-sync repo <你的仓库地址>")


# ------------------------------------------------------------ 目录链接
def is_link(p: Path) -> bool:
    if p.is_symlink():
        return True
    if sys.platform == "win32":
        import ctypes
        a = ctypes.windll.kernel32.GetFileAttributesW(str(p))
        return a != -1 and bool(a & 0x400)
    return False


def make_link(link: Path, target: Path) -> None:
    link.parent.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":
        r = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)],
                           capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(r.stderr.strip())
    else:
        link.symlink_to(target, target_is_directory=True)


def remove_link(link: Path) -> None:
    try:
        link.unlink()
    except OSError:
        os.rmdir(link)


def link_all() -> None:
    """把仓库 skills/ 链接到所有 agent;断链/指错的链接自动重建。"""
    if not SKILLS.is_dir():
        sys.exit(f"[!] 未找到 skills 目录: {SKILLS}")
    for agent, d in AGENTS.items():
        d.mkdir(parents=True, exist_ok=True)
        for src in sorted(SKILLS.iterdir()):
            if not (src / "SKILL.md").is_file():
                continue
            dst, target = d / src.name, src.resolve()
            if is_link(dst) and dst.resolve() == target:
                continue
            if dst.exists() and not is_link(dst):
                print(f"[skip] {agent:<9} -> {src.name} 已存在且非链接")
                continue
            if is_link(dst):
                remove_link(dst)
            make_link(dst, target)
            print(f"[link] {agent:<9} -> {src.name}")


# ------------------------------------------------------------ 命令
def cmd_repo(url: str) -> None:
    global ROOT, SKILLS
    ROOT = Path.cwd().resolve()
    SKILLS = ROOT / "skills"
    git("init")
    git("remote", "remove", "origin", check=False) if has_origin() else None
    git("remote", "add", "origin", url)
    save_root(ROOT)
    print(f"[repo] skill 仓库已设置: {url}")


def cmd_push(message: str) -> None:
    load_root()
    require_repo()
    collect_agent_skills()
    link_all()
    git("add", "-A")
    if git("status", "--porcelain", out=True):
        git("commit", "-m", message)
        print(f"[push] 已提交: {message}")
    else:
        print("[push] 无改动,跳过提交")
    r = subprocess.run(["git", "push", "-u", "origin", "HEAD"],
                       cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"[!] 推送失败(远端可能更新了),先运行 pull 合并:\n{r.stderr.strip()}")


def cmd_pull() -> None:
    load_root()
    require_repo()
    if git("status", "--porcelain", out=True):
        sys.exit("[!] 本地有未提交改动,先运行 push 上传,再 pull")
    git("pull", "--ff-only")
    link_all()
    print("[pull] 已拉取最新并重新同步")


def cmd_status() -> None:
    load_root()
    print(f"仓库: {ROOT}\n")
    for agent, d in AGENTS.items():
        print(f"[{agent}]")
        if not d.exists():
            print("  (目录不存在)\n")
            continue
        for p in sorted(x for x in d.iterdir() if x.is_dir() or is_link(x)):
            ok = is_link(p) and p.resolve() == (SKILLS / p.name).resolve()
            print(f"  {p.name:<34} -> 仓库(OK)" if ok else f"  {p.name:<34} 未同步")
        print()


# ------------------------------------------------------------ 入口
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="agent-brain-sync",
        description="把 skill 同步到所有 agent,并存/取你自己的 skill 仓库",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("repo", help="一次性设置你的 skill 仓库")
    r.add_argument("url", help="仓库地址,如 https://github.com/你/my-skills.git")
    r.set_defaults(func=lambda a: cmd_repo(a.url))

    s = sub.add_parser("push", help="同步到所有 agent 并上传到仓库")
    s.add_argument("-m", "--message", default="update skills", help="提交信息")
    s.set_defaults(func=lambda a: cmd_push(a.message))

    g = sub.add_parser("pull", help="从仓库拉取最新并重新同步")
    g.set_defaults(func=lambda a: cmd_pull())

    for name, fn in (("status", cmd_status),):
        h = sub.add_parser(name, help=argparse.SUPPRESS)
        h.set_defaults(func=lambda a, f=fn: f())

    return p


def main() -> None:
    load_root()
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
