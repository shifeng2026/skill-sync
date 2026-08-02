# agent-brain-sync — 一套 Skill，所有 Agent，所有电脑

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://www.python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg)](skill_sync.py)
[![Agent](https://img.shields.io/badge/Agent-Skills-8A2BE2.svg)](https://agent-skills.readthedocs.io)

把你的 Agent Skills 同步到 opencode / Claude Code / Codex / Gemini，
并存/取你自己的 skill 仓库，跨电脑、跨工具保持一致。

> **一套 Skill，所有 Agent，所有电脑** —— 写一次，到处用。零依赖，纯 Python，3 个命令。

同一份 `SKILL.md`（开放 Agent Skills 标准）在所有工具里通用，唯一差别是安装目录。
本工具把这些目录链接到你的本地 `skills/` 文件夹，并负责 git 上传/拉取。

## 安装(一次性)

工具是独立脚本，不绑定任何仓库。把 `skill_sync.py` 放到任意 PATH 目录
（Windows 也可用仓库里的 `bin/agent-brain-sync.cmd`），全局可用。

## 用法(3 个命令)

在**你的技能仓库目录**里运行：

```bash
agent-brain-sync repo <url>      # 一次性设置你的 skill 仓库地址
agent-brain-sync push -m "消息"   # 同步到所有 agent + 提交 + 上传到你的仓库
agent-brain-sync pull            # 从你的仓库拉取最新 + 重新同步到所有 agent
```

使用示例：

```bash
mkdir my-skills && cd my-skills   # 你的技能仓库(建议 git 私有)
# 放入 skills/<名字>/SKILL.md ...
agent-brain-sync repo https://github.com/你/my-skills.git
agent-brain-sync push -m "init skills"  # 一条龙: 链接agent → 提交 → 推送
# 换电脑: git clone 你的私有仓库 → agent-brain-sync install... (push/pull 同理)
```

## 防护机制(防不同步)

| 机制 | 实现 |
|---|---|
| agent ↔ 仓库 | 默认 **junction/symlink**，同一物理文件，物理上不可能分叉 |
| 拉取前查脏 | `pull` 前检查工作区，有未提交改动即拒绝并提示 |
| 只快进合并 | `pull` 用 `--ff-only`，避免意外 merge 提交 |
| 自愈链接 | 每次操作后重建断链/指错的链接 |
| 推送被拒提示 | 远端有更新时提示先 `pull` 合并 |

## 支持的工具目录

| agent | 目录 |
|---|---|
| opencode | `~/.config/opencode/skills` |
| claude | `~/.claude/skills` |
| codex | `~/.codex/skills` |
| gemini | `~/.gemini/antigravity/skills` |

## 目录结构

```
.
├── skill_sync.py           ← 工具本体(Python 3.8+,零依赖)
├── bin/agent-brain-sync.cmd ← Windows 全局命令包装器
├── templates/skill-template.md  ← 新建 skill 的写作模板
└── skills/                 ← 示例(可选),你的 skills 放你自己的私有仓库
```

> 提示：改完 skill 内容后重启对应 agent 才会重新加载。工具代码无个人数据可随意公开；
> `skills/` 是你的知识，建议用私有仓库。
