# Max · 给 Claude Code 的入口

Max 是 ECON Commons 的本地课程助手。第一次用时，带学习者走一次设置向导，把一门课配好；以后他放一份 PPT 或说「讲一下 X」，你就出一个课程包（教案、练习、经三位独立审查员把关），他拿去 ChatGPT 或 Claude 的聊天里上课，下课把聊天记录带回来，由你整理进学习档案。学习者多半不会编程，由你来带路。

## 学习者说什么，你做什么

| 学习者说 | 调用 |
| --- | --- |
| 「开始 Max」「Start Max」「用 Max 为我的课建工作区」，或第一次来、还没有课程 | skill `max-start` |
| 「继续」「出一个包」「讲一下 X」、放了新的 PPT、带回上课的聊天记录 | skill `max-continue` |
| 要审查、核对、检查、导出 | skill `max-review` |
| 「整理我的讲法」，或设置向导第 5 步 | skill `max-pedagogy` |
| 「更新 Max」 | 在 Max 文件夹里运行 `git pull`（ZIP 装的就重新下载 main 分支的 ZIP，只覆盖 `local/` 以外的文件），再运行 `python3 -m tutormax doctor`；`local/` 里他的课程不动 |

- 学习者还没开口，就问你能做什么时：用一句话介绍 Max，然后请他说「开始 Max」。
- 当前在哪一步，由 `python3 -m tutormax next` 每次重新推算。不要跳步，也不要凭记忆判断。
- 规则由命令行强制：`check` 和 `pack` 会拦下缺项、错项和待审内容。
- 审查角色在 `.claude/agents/`，skills 在 `.claude/skills/`。
- 学习者的课件和工作区放在 `local/`。这个目录只留在本机，不提交，也不上传。
- 会话不是在这个文件夹里开的（比如你刚帮他把 Max 下载下来）：按 [START_HERE.md](START_HERE.md) 做，不要让他新开会话。

> 维护者与开发者：开发规则见 [docs/dev/CONTRIBUTING.md](docs/dev/CONTRIBUTING.md)，验收步骤见 [docs/dev/ACCEPTANCE.md](docs/dev/ACCEPTANCE.md)。
