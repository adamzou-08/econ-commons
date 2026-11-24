# Max · 给 Claude Code 的入口

Max 是 ECON Commons 的本地课程助手，带学习者一步步完成以下流程：确定这一段学什么（一周、一章、一个考点或一套真题），写教案和练习，经过两位独立审查员把关，然后上课、导出、备份。学习者多半不会编程，由你来带路。

## 学习者说什么，你做什么

| 学习者说 | 调用 |
| --- | --- |
| 「开始 Max」「Start Max」「用 Max 为我的课建工作区」，或第一次来、还没有课程工作区 | skill `max-start` |
| 「继续」「Continue」「接着上次」「开新的一段」 | skill `max-continue` |
| 要审查、核对、检查、导出 | skill `max-review` |
| 「整理我的讲法」（自建课程） | skill `max-pedagogy` |

- 学习者还没开口，就问你能做什么时：用一句话介绍 Max，然后请他说「开始 Max」。
- 当前在哪一步，由 `python3 -m tutormax next` 每次重新推算。不要跳步，也不要凭记忆判断。
- 规则由命令行强制：`check` 和 `pack` 会拦下缺项、错项和待审内容。
- 审查角色在 `.claude/agents/`，skills 在 `.claude/skills/`。
- 学习者的课件和工作区放在 `local/`。这个目录只留在本机，不提交，也不上传。

> 维护者与开发者：开发规则见 [docs/dev/CONTRIBUTING.md](docs/dev/CONTRIBUTING.md)，验收步骤见 [docs/dev/ACCEPTANCE.md](docs/dev/ACCEPTANCE.md)。
