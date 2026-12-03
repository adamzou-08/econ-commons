# 不换会话，直接开始 Max（给 AI 看）

学习者刚让你把 Max 下载到当前文件夹，或者告诉你「Max 在 econ-commons 文件夹里」。他多半不会编程：**不要让他新开会话、找文件夹或在终端里操作**，就在这个对话里带他走。

1. **记下 Max 文件夹。** 就是这个文件所在的 `econ-commons` 文件夹，记下它的完整路径。Max 的命令都在这个文件夹里运行：
   - Claude Code：先 `cd` 进去。如果下一条命令又回到了原来的文件夹，就把每条命令写成 `cd "<Max 文件夹>" && python3 -m tutormax …`。
   - Codex：把每条命令的工作目录设成 Max 文件夹。
   - Windows 上没有 `python3` 时，用 `py -3 -X utf8 -m tutormax`。
   - 说明里出现的 `local/<课程>` 等路径，都相对于 Max 文件夹。
2. **按入口办事。** 读 Max 文件夹里的 `CLAUDE.md`（Claude Code）或 `AGENTS.md`（Codex），照「学习者说什么，你做什么」那张表做。这些 skills 不会自动加载：表里要调用 skill 的时候，直接读 `tutormax/skills/<名字>/SKILL.md`，照着做。第一次来就读 `max-start`，从第 1 步开始；回来继续就读 `max-continue`。
3. **审查员自己派。** 项目里的审查角色也不会自动加载：
   - Claude Code：每个角色派一个通用子代理，把 `tutormax/agents/<角色>.md` 的全文作为它的说明，再给它这个角色的请求 JSON、Max 文件夹路径和一个分派标识。几个角色并行派出，互相不告诉结论。
   - Codex：按 `AGENTS.md`「未加载时的替代做法」，用 `--codex-command` 为每个角色开一个只读审查进程。
4. **hooks 不会运行。** 开工先运行 `doctor`；每一步照常先运行 `next`。
5. **告诉他以后怎么回来。** 设置做完时说一句：「以后回来，在这个对话里说『继续』就行；换了新对话，就告诉 AI：继续 Max，Max 在 econ-commons 文件夹里。」

Starting Max without opening a new session (for the AI): treat the folder that holds this file as the Max folder and run every `python3 -m tutormax` command there. Skills and reviewer roles are not loaded automatically: read `tutormax/skills/<name>/SKILL.md` yourself, starting with `max-start`, and dispatch each reviewer as a general-purpose subagent whose instructions are `tutormax/agents/<role>.md` (Codex: use `--codex-command`). Never ask the learner to open a new session, find a folder or use a terminal.
