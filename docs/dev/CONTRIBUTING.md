# 开发规则（Claude × GPT 协作）

根目录的 `CLAUDE.md`（以及以后的 `AGENTS.md`）是给**使用 Max 的学生的 AI** 读的运行说明，不写开发规则。开发规则都在这里。

> 语言、术语、任务单和报告模板、模块分工、代码风格：见 [CONVENTIONS.md](CONVENTIONS.md)。

## 分工

| 谁 | 负责 |
| --- | --- |
| 维护者（Adam Zou） | 产品决定、仓库与发布权限、教学内容的最终认可、找同学试用 |
| Claude（Claude Code） | 架构与任务拆分；审每个改动、复跑测试后合并；教学内容（Pro 的教学方法、示范对话、风格测试）；在 Claude Code 里真实分派审查角色；网站接入；发布前的隐私与版权审计 |
| GPT（Codex，max 推理） | 按 `docs/tasks/T-xx.md` 写代码和测试。模型见下方「模型分工」 |

## 模型分工（维护者 2026-11-23 定）

| 模型 | 用于 |
| --- | --- |
| `gpt-6.2-astra` | 硬编程、严格而复杂的代码：多阶段状态推导与门禁、安全边界（本地服务、上传、沙箱）、跨平台进程、格式迁移 |
| `gpt-6.2-sol` | 其余：一般 CLI、导入导出、构建参数、文档与测试补充 |

由 Claude 评估每个任务该用哪个，并在任务单开头写明模型和理由。

## 一个任务怎么走

1. Claude 写任务单 `docs/tasks/T-xx.md`：目标、不做什么、可改文件、验收标准。
2. GPT 在独立 worktree（分支 `gpt/T-xx`）里完成。**GPT 不 commit、不 push、不切分支、不改 git 配置**；改动留在工作区，最后写 `docs/tasks/T-xx.report.md`（改了什么、怎么验证、没做到的、需要谁决定的）。
3. Claude 读 diff、复跑测试和隐私检查、必要时修改，然后以维护者署名提交到 `gpt/T-xx` 并合并进 `main`。
4. CI（Linux、Windows）全绿，并且在本机 Mac 上用 `python3` 和 macOS 自带的 `/usr/bin/python3` 各跑一遍全部测试，才算完成。
   - 2026-11-24 维护者决定：CI 不再跑 macOS。GitHub 的 macOS runner 长期排不上队，macOS 由合并前的本机测试覆盖。

## 硬规则

- **隐私与版权**：不加入课程原件、个人资料、本机绝对路径、邮箱。每次交付前运行 `python3 scripts/privacy_check.py`。规则只能收紧，放宽要维护者同意。
- **教学内容归 Claude 和维护者**：`pro/` 下的 Markdown 讲法、公式、指令，以及 `examples/` 的教学文字，代码任务不得改写，除非任务单写明。需要样例数据时在测试的临时目录里造。
- **依赖**：只用 Python 标准库，兼容 3.9（macOS 自带的 `python3`）。需要第三方包时由任务单明确允许。
- **跨平台**：用 `pathlib`；文本一律 UTF-8、LF；不调用只在某个 shell 存在的命令；子进程用参数列表。
- **面向学生的文字**（命令输出、错误提示、安装指南）：中英双语，白话，一步一条命令；术语保留 English。
- **测试**：`python3 -m unittest discover -s tests` 全过；新功能必须带测试；不删已有断言。
- **离线**：GPT 运行在无网络沙箱里。需要外部事实（例如 Codex 的配置格式）时，用本机命令（`codex --help` 等）核实；核实不了就在报告里写明假设。

## 内容闸门

Pro 的核心教学文件中，`TEACHING_SKILL.md` 已在 2026-11-24 完成（七段格式，维护者笔记加风格库，见 [design/teaching-skill.md](../design/teaching-skill.md)）；示范对话和风格测试由 Claude 按 TEACHING_SKILL 起草、维护者审阅，Pro 1.0 起所有条目都是 `ready`。以后新增的教学文件在审阅前标记为 `gated`，构建会跳过并列出缺项（`1.x` 版本不允许有 `gated`）。维护者自己整理的二手资料（公式表、章节笔记、讲法卡）已获准在 Pro 中公开（2026-11-23）。课程原件和商业题库的私人练习笔记始终不公开。
