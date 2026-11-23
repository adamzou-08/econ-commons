---
name: max-new-course
description: 当学习者说「用 Max 为我的课建工作区」或要求用 Max 开始一门新课时使用。
---

## 收到「用 Max 为我的课建工作区」时

先问课程名称、授课语言和这次想解决的问题。学校、周次、syllabus、PPT 以及个人笔记由学习者选择。先确认用户愿意让本机代理处理哪些材料，再登记到私人工作区。用一两句话说明预期产物和此次核对依据，等学习者确认范围。

~~~sh
python3 -m tutormax init local/my-course --course "课程名称" --language zh --author-session "本次真实作者会话标识"
~~~

照 examples/probability/scope.json 编辑 local/my-course/scope.json。sources 的文件路径从该工作区 inputs/ 开始，kind 可选 syllabus、slides、reference、personal-note。目标使用不重复的 ID、描述和 refs 页码/小节。只有目标时 sources 与 refs 可为空，basis 将记为 learner-goals。教学参考与私人笔记只充当辅助。将用户认可的讲法写进 pedagogy.md，例如「先列举再给公式」，原笔记留在私人工作区。只有学习者确实确认这次目标后才将 confirmed 置为 true。

写 TEACHER.md、PRACTICE.md、ANSWERS.md。二级标题分别以 U1、Q1、Q1 开头，题目与答案一一对应。教案关联应试做法与直觉或反例，包含一次停顿提问和一道变式。然后执行前面的双审和导出。审查角色只读，只有主会话负责记录与修稿。普通 Chat 用户走 Pro 的独立聊天步骤。

Claude Code 会从本项目的 .claude/agents/ 加载两个定义。项目角色与独立上下文的机制见[官方说明](https://code.claude.com/docs/en/sub-agents)。
