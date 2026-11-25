# ECON Commons

和 AI 助教一起学大一经济学的三种方式 · Three ways to learn with an AI tutor.

| 版本 | 是什么 | 你需要 |
| --- | --- | --- |
| **Lite** | 直接下载课程包开课。 | ChatGPT 或 Claude 账号 |
| **Pro** | 我的教学方法，配你自己的课件。Specialised in ECON0010 / ECON0005。 | ChatGPT 或 Claude 会员（用 Project），你从 Moodle 下载的 syllabus 和 slides |
| **Max** | Build your own：在自己电脑上用 Claude Code 或 Codex，为任何一门课搭私人 AI 助教。 | Claude Code 或 Codex、Python 3.9+、git |

网站：[ECON Commons](https://claude.ai/artifact/RbKSUHmj2rBdfyfyPtrfAp)（Lite 下载、Pro 引导、Max 介绍）。

> **状态：开发中。** Pro 1.0 与 Max 0.1 还没有发布。路线图见 [docs/ROADMAP.md](docs/ROADMAP.md)。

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

代码与原创内容：MIT © 2026 Adam Zou。MIT 只覆盖代码和原创内容；`tutormax/assets/pets/` 里的角色图来自 CrossPet，按 CC BY-NC-SA 4.0 使用（见该文件夹的 LICENSE.md）。课程名称（ECON0005、ECON0010）只用于说明适用范围；本项目与 UCL 无官方关系。
