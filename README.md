# ECON Commons

和 AI 助教一起学大一经济学的三种方式 · Three ways to learn with an AI tutor.

| 版本 | 是什么 | 你需要 |
| --- | --- | --- |
| **Lite** | 直接下载课程包开课。 | ChatGPT 或 Claude 账号 |
| **Pro** | 我的教学方法，配你自己的课件。Specialised in ECON0010 / ECON0005。 | ChatGPT 或 Claude 会员（用 Project），你从 Moodle 下载的 syllabus 和 slides |
| **Max** | Build your own：在自己电脑上用 Claude Code 或 Codex，为任何一门课搭私人 AI 助教。 | Claude 桌面版里的 Code（Claude Pro）或 Codex（ChatGPT Plus）、Python 3.9+ |

网站：[ECON Commons](https://claude.ai/artifact/RbKSUHmj2rBdfyfyPtrfAp)（Lite 下载、Pro 引导、Max 介绍）。

> **状态：** Pro 1.2 已发布（在网站下载）；Max 可以开始用，见下面三步。路线图见 [docs/ROADMAP.md](docs/ROADMAP.md)。

## 开始用 Max · Start Max

1. 装好 Claude 桌面版（用里面的 **Code**）或 Codex。
2. 新开一个会话，把这段话发给它：

   > 请帮我安装 Max：把 https://github.com/adamzou-08/econ-commons 下载到我的「文稿」文件夹（Windows 是「文档」），文件夹名叫 econ-commons。有 git 就用 git clone；没有 git 就下载这个仓库 main 分支的 ZIP 并解压。完成后告诉我文件夹的完整位置，再提醒我在这个文件夹里新开一个会话，说「开始 Max」。

3. 在 `econ-commons` 文件夹里新开一个会话，说 **开始 Max**。它会带你走一次设置；以后放进课件或说「继续」，就拿到一个课程包，去 ChatGPT 或 Claude 里上课。

In English: install the Claude desktop app (use **Code**) or Codex, ask it to download this repository into a folder named `econ-commons` (git clone, or the main-branch ZIP), then start a new session in that folder and say **Start Max**. Installation details: [macOS](docs/install-macos.md) · [Windows](docs/install-windows.md).

## 仓库里有什么

| 位置 | 内容 |
| --- | --- |
| `pro/` | Pro 资源包的源文件：教学方法、公式表、Project 指令、备课 / 范围核对 / 正确性复查指引 |
| `tutormax/` | Max 工作区命令，通过 `python3 -m tutormax` 运行 |
| `scripts/` | 维护者工具，包括 Pro 构建、demo 验证和隐私检查 |
| `.claude/agents/` | Max 的只读审查角色：coverage-check、math-check |
| `examples/probability/` | 原创示例课（条件概率），用来演示 Max 从范围到导出的全流程 |
| `docs/` | 路线图、开发任务单、demo 说明 |

在仓库根目录用 Python 3.9 或更新版本查看 Max 命令，无需安装。Run this command from the repository root with Python 3.9 or later. No installation is needed.

~~~sh
python3 -m tutormax --help
~~~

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
