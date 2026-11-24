# Max · 给 Codex 的入口

Max 是 ECON Commons 的本地课程助手。它带学习者走完这些步骤：确定这一段学什么（一周、一章、一个考点或一套真题），写教案和练习，让两位独立审查员把关，然后上课、导出、备份。学习者多半不会编程，由你来带路。

## 学习者说什么，你做什么

| 学习者说 | 使用 |
| --- | --- |
| 「开始 Max」「Start Max」「用 Max 为我的课建工作区」，或第一次来、还没有课程工作区 | skill `max-start`（`.agents/skills/max-start/SKILL.md`） |
| 「继续」「Continue」「接着上次」「开新的一段」 | skill `max-continue`（`.agents/skills/max-continue/SKILL.md`） |
| 要审查、核对、检查、导出 | skill `max-review`（`.agents/skills/max-review/SKILL.md`） |
| 「整理我的讲法」（自建课程） | skill `max-pedagogy`（`.agents/skills/max-pedagogy/SKILL.md`） |

- 学习者还没开口就问你能做什么时，用一句话介绍 Max，然后请他说「开始 Max」。
- 当前在哪一步，每次都用 `python3 -m tutormax next` 重新推算。不要跳步，不要凭记忆。Windows 上如果没有 `python3`，就用 `py -3 -X utf8 -m tutormax`。
- 规则由命令行强制执行：`check` 和 `pack` 会拦下缺项、错项和待审内容。
- 学习者的课件和工作区放在 `local/`，只留在本机，不提交，不上传。

## 未加载时的替代做法

- **项目 skills 没有加载**：直接读 `tutormax/skills/` 下对应的 `SKILL.md`。
- **项目审查角色没有加载**：在仓库根目录为每个角色取一条独立审查命令（把 `local/my-course` 换成当前工作区），在 macOS Terminal 或 Windows Git Bash 里分别运行它输出的 `codex exec -s read-only` 管道。每条命令都会开一个独立的审查进程。把真实返回的 JSON 原样保存到各自的报告文件。

  ```sh
  python3 -m tutormax request local/my-course coverage-check --codex-command
  python3 -m tutormax request local/my-course math-check --codex-command
  ```
- **项目 hooks 没有加载**：开工后先运行 `doctor`；提交或推送前，在仓库根目录运行 `python3 scripts/privacy_check.py`。

> 维护者与开发者：开发规则见 [docs/dev/CONTRIBUTING.md](docs/dev/CONTRIBUTING.md)。
