# skill-sync — 一套 Skill，所有 Agent，所有电脑

用私有 Git 仓库把你的 Agent Skills 同步到 opencode / Claude Code / Codex / Gemini。
同一份 `SKILL.md`（开放 Agent Skills 标准）在所有工具里通用，唯一差别是安装目录。
本工具负责把这层差别抹平：一条命令，把 skills 链接（或复制）到所有 agent 的目录。

## 它是做什么的

| 命令 | 作用 |
|---|---|
| `python skill_sync.py install` | 把 `skills/` 里所有 skill 链接到本机所有 agent 目录（Windows 用 junction，macOS/Linux 用 symlink，只留一份文件） |
| `python skill_sync.py install --copy` | 某些 agent 不支持链接时，改用复制 |
| `python skill_sync.py pull` | `git pull` 拉取最新 + 重新链接 |
| `python skill_sync.py push -m "消息"` | 提交并推送到远程 |
| `python skill_sync.py status` | 查看各 agent 目录的链接状态 |
| `python skill_sync.py list-agents` | 列出支持的 agent 与目录 |

## 支持的 agent 目录

| agent | 目录 |
|---|---|
| opencode | `~/.config/opencode/skills` |
| claude | `~/.claude/skills` |
| codex | `~/.codex/skills` |
| gemini | `~/.gemini/antigravity/skills` |

## 安装(一次性)

工具是独立脚本,不跟仓库绑定,装一次全局可用:

```bash
# 方式一:把 skill_sync.py 放到任意 PATH 目录(或加一个别名)
# Windows 可直接用仓库里的 bin/skill-sync.cmd,把该目录加进 PATH
```

安装后,`skill-sync`(或 `python skill_sync.py`)在**任何目录**运行,
都同步"当前目录"下的 `skills/` 与 git 仓库。

## 快速开始(你的私有仓库,一步到位)

```bash
# 1. 建你的 skills 私有仓库(内容是你自己的知识,保持私有)
mkdir my-skills && cd my-skills
git init

# 2. 把每个 skill 做成一个含 SKILL.md 的文件夹
mkdir -p skills
#    skills/my-skill/SKILL.md ...

# 3. 一键链接到本机所有 agent(opencode/claude/codex/gemini)
skill-sync install

# 4. 推送到你自己的远程
git remote add origin <你的私有仓库地址>
skill-sync push -m "init skills"
```

**不需要 clone 任何人的模板仓库,不需要切换 remote。**

换电脑时:

```bash
git clone <你的私有仓库地址> my-skills
cd my-skills
skill-sync install
```

改完 skill 内容后:`skill-sync push -m "更新xxx"`;另一台电脑 `skill-sync pull`。

## 目录结构

```
.
├── skill_sync.py            ← 同步工具本体(跨平台,零依赖,Python 3.8+)
├── bin/skill-sync.cmd       ← Windows 全局命令包装器(装进 PATH 即可用)
├── templates/
│   └── skill-template.md    ← 新建 skill 时的写作模板
└── skills/                  ← 示例(可选);你自己的 skills 放自己的私有仓库
```

## 配合 AI 使用

把 `templates/skill-template.md` 作为写作模板，对话结束后让 AI 按模板把你的知识整理成 `SKILL.md`，
再用 `push` 同步到所有电脑、所有工具。

## 提示

- 改完 skill 内容后，重启对应 agent 才会重新加载。
- `skills/` 里的内容是你自己的知识，建议用**私有**仓库保存；本工具代码本身无个人数据，可随意公开。
- 需要 Python 3.8+，无第三方依赖。
