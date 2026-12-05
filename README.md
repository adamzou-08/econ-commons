<div align="center">

# ECON Commons

**把每周的课，交给你自己的 AI 助教。**<br>
Learn each week of class with your own AI tutor.

[网站 Website](https://claude.ai/artifact/RbKSUHmj2rBdfyfyPtrfAp) · [开始用 Max](#开始用-max--start-max) · [下载 Lite / Pro](https://github.com/adamzou-08/econ-commons-packs/releases) · [路线图 Roadmap](docs/ROADMAP.md)

</div>

## 三个版本 · Three versions

| | 适合谁 | 从哪开始 | 状态 |
| --- | --- | --- | --- |
| **Lite** | 想马上开课、跟着每周进度走 | [每周学习包](https://github.com/adamzou-08/econ-commons-packs/releases/tag/lite) | ✅ 现在可用 |
| **Pro** | 想用自己的 syllabus 和 slides 备课 | [前置资料包](https://github.com/adamzou-08/econ-commons-packs/releases/tag/pro-v1.2.0) | ✅ 1.2.0 |
| **Max** | 别的课程，或想定制自己的讲法 | 就是这个仓库，发一句话给 AI 就能装好 | ✅ 0.1.0 |

Lite 和 Pro 只需要 ChatGPT 或 Claude 账号，图文教程在[网站](https://claude.ai/artifact/RbKSUHmj2rBdfyfyPtrfAp)上。Max 需要电脑上的 Claude 桌面版（Code）或 Codex，不需要会编程。

Lite and Pro need only a ChatGPT or Claude account. Max runs on your computer with the Claude desktop app (Code) or Codex.

## 开始用 Max · Start Max

1. 打开 Claude 桌面版里的 **Code**（或者 Codex），新开一个会话，文件夹用默认的就行。
2. 把这段话发给它：

   > 请帮我安装并开始 Max：在当前文件夹里新建 econ-commons 文件夹，把 https://github.com/adamzou-08/econ-commons 下载进去（有 git 就用 git clone；没有就下载 main 分支的 ZIP 解压）。下载好后不要让我新开对话：读 econ-commons/START_HERE.md，照着它在这个对话里直接带我开始。

之后它会一步一步问你，你只要回答、遇到权限提示点「允许」。以后回来，在同一个对话里说「继续」。

In English: open **Code** in the Claude desktop app (or Codex), start a session in any folder, and send: *"Please install and start Max for me: create an econ-commons folder here, download https://github.com/adamzou-08/econ-commons into it (git clone if git is available, otherwise the main-branch ZIP), then read econ-commons/START_HERE.md and start right here in this conversation."* Details: [macOS](docs/install-macos.md) · [Windows](docs/install-windows.md).

## Max 怎么工作 · How Max works

| 阶段 | 做什么 |
| --- | --- |
| **一次设置** | 选课程，放进 syllabus 和 slides，定学习节奏。可选：提炼你喜欢的讲法、装 SymPy / Manim、登记公开课补充、开学习档案。 |
| **出一个课程包** | 定这一段学什么 → AI 写教案、练习和答案 → 三位独立审查员分别核对范围与出处、数学、每一步学生能否跟上 → 导出 ZIP。 |
| **上课** | 把 ZIP 交给 ChatGPT 或 Claude 的新对话，粘开课指令：一条消息讲完一个知识点，先做题，再讲为什么。 |
| **课后** | 把聊天记录带回来，Max 记下你会了什么、卡在哪里，安排下一段先复习什么。 |

所有进度都存在你电脑上的普通文件里，可以读，也可以改；写课的 AI 不给自己打分。

## 仓库里有什么 · What's here

| 位置 | 内容 |
| --- | --- |
| `tutormax/` | Max 本体：命令（`python3 -m tutormax`）、skills、审查角色、中英文案 |
| `.claude/` · `.agents/` · `CLAUDE.md` · `AGENTS.md` | Claude Code 与 Codex 的接入文件，由 `tutormax/` 同步生成 |
| `pro/` | Pro 前置资料包的源文件：讲法、公式表、项目指令、打包工具 |
| `examples/` | 原创示例课（条件概率），演示从定范围到导出 |
| `docs/` | 安装说明、设计文档、路线图、开发任务单 |
| `scripts/` · `tests/` | 维护者工具（Pro 构建、验收、隐私检查）和测试 |

## 不在仓库里的东西

- **任何课程原件**（syllabus、slides、讲义、教材扫描）。学生自己从 Moodle 下载，只在自己的电脑或自己的 AI Project 里使用。
- 个人课程工作区、聊天记录、学生数据、私人练习笔记。

[`scripts/privacy_check.py`](scripts/privacy_check.py) 在每次提交前和 CI 里检查这些内容，有一项命中就拦截。

## 参与开发

- 规则：[docs/dev/CONTRIBUTING.md](docs/dev/CONTRIBUTING.md)
- 任务单：[docs/tasks/](docs/tasks/)
- 本地测试：`python3 -m unittest discover -s tests` 和 `python3 scripts/privacy_check.py`

## License

代码与原创内容：MIT © 2026 Adam Zou。课程名称（ECON0005、ECON0010）只用于说明适用范围；本项目与 UCL 无官方关系。
