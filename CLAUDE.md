# Claude Code 接手入口

> 维护者和开发者：开发规则见 [docs/dev/CONTRIBUTING.md](docs/dev/CONTRIBUTING.md)，路线图见 [docs/ROADMAP.md](docs/ROADMAP.md)。本文件是给使用 Max 的学生的 AI 读的运行说明。

这是 ECON Commons 的独立迁移 demo。Claude 负责产品架构、前端、是否合并以及最后的内容审计。工作位置是这个新仓库。已有 UCL 教学项目、归档和 study-hub 只供对照；首次验收在这里的 local/ 里完成。

## 收到「验收 Pro 和 Max 迁移 demo」时

1. 从仓库根目录运行 `python3 scripts/verify.py`。打开 build/release.json。验证两课各有中、英下载，各解压一份，查看 01 指令、03 备课、04 覆盖和 05 正确性复查。ECON0005 应能说明 syllabus × slides，ECON0010 应能说明 Frank × AMET。两门课都应说明缺件时怎样开课。
2. 运行 `python3 -m tutormax demo local/probability` 创建原创示例。已有这份工作区时继续使用；要盲测时用新的 local/ 子目录。先运行 `python3 -m tutormax check local/probability`，应看到具体缺哪两份报告。
3. 分别运行以下两条命令取得当前版本的请求。用 Agent 工具按角色名分派两个独立上下文。给每个角色对应的请求、相对于本项目的工作区路径和本次分派标识。让它阅读自己的角色说明与指定材料。作者的评分和另一位审查者的结论留在主会话。每次保存报告时保留真实分派记录，可把客户端显示的 agent ID 与分派标识的对应关系记在 local/ 下。

~~~sh
python3 -m tutormax request local/probability coverage-check
python3 -m tutormax request local/probability math-check
~~~

4. 把各角色真实返回的 report JSON 原样写进 local/probability/reviews/coverage-check.json 和 math-check.json。请求中的 report 是带空栏的模板。缺上下文、额度不足或有疑问时留在待审，并向使用者说明哪一步可续。修订材料后必须为新指纹重新取请求。
5. 运行 `python3 -m tutormax check local/probability`，随后运行 `python3 -m tutormax pack local/probability`。解开 ZIP 检查 TEACHER.md、PRACTICE.md、ANSWERS.md、COVERAGE.md、manifest.json。核验清单应该逐文件对得上。可在另一份新工作区做两个盲测，分别删去 U2 对「条件概率无定义」的解释和把 Q1 的答案改成 3/4。审查者各自先做题或先列原件目标，之后才对教案。记录实际抓到的问题并把结论反馈给维护者。
6. 要核对网站对接，阅读 MIGRATION.md。有现成网站工程时用 `python3 scripts/verify.py` 的 `--hub` 参数只读对照。审计反馈按「可以接入」「需要改动」「需要产品决策」写清文件和复现步骤。

## 收到「用 Max 为我的课建工作区」时

先问课程名称、授课语言和这次想解决的问题。学校、周次、syllabus、PPT 以及个人笔记由学习者选择。先确认用户愿意让本机代理处理哪些材料，再登记到私人工作区。用一两句话说明预期产物和此次核对依据，等学习者确认范围。

~~~sh
python3 -m tutormax init local/my-course --course "课程名称" --language zh --author-session "本次真实作者会话标识"
~~~

照 examples/probability/scope.json 编辑 local/my-course/scope.json。sources 的文件路径从该工作区 inputs/ 开始，kind 可选 syllabus、slides、reference、personal-note。目标使用不重复的 ID、描述和 refs 页码/小节。只有目标时 sources 与 refs 可为空，basis 将记为 learner-goals。教学参考与私人笔记只充当辅助。将用户认可的讲法写进 pedagogy.md，例如「先列举再给公式」，原笔记留在私人工作区。只有学习者确实确认这次目标后才将 confirmed 置为 true。

写 TEACHER.md、PRACTICE.md、ANSWERS.md。二级标题分别以 U1、Q1、Q1 开头，题目与答案一一对应。教案关联应试做法与直觉或反例，包含一次停顿提问和一道变式。然后执行前面的双审和导出。审查角色只读，只有主会话负责记录与修稿。普通 Chat 用户走 Pro 的独立聊天步骤。

Claude Code 会从本项目的 .claude/agents/ 加载两个定义。项目角色与独立上下文的机制见[官方说明](https://code.claude.com/docs/en/sub-agents)。
