---
name: max-continue
description: 学习者说「继续」「Continue」「出一个包」「讲一下 X」、放了新的 PPT，或者带回上课的聊天记录、课后报告时使用。设置没做完就接着做设置；做完了就出一个课程包，或者把聊天记录整理进学习档案。
---

# 继续 Max：出包和课后回流

遵守 `max-start` 的全程规则：每一步前运行 `python3 -m tutormax next --json`，一次只问一件事，讲人话，命令由你运行。出包循环的每一步也按 `max-start` 的顺序做：贴出 `next --card` 的卡片 → 马上用可点的选项提问 → 按回答执行。

## 0 先看现在在哪

- `local/` 下有多门课时，`next` 会列出来，用选择题请他选。
- `current.id` 是 `migrate`：这是旧版 Max 的工作区。用一句话说明「Max 换了新结构，要整理一下文件夹，内容不变」，运行 `next` 给出的迁移命令，再继续。
- `current.id` 是设置向导的步骤（`environment` … `learner`）：说「设置还差第 N/8 步」，按 `max-start` 对应的那一节做。
- 其余情况在出包循环里，按下面对应的一节做。开口第一句说「<课程> · 第 <编号> 包 · <步骤>」。
- 他带来了聊天记录或课后报告：先做第 6 节，再回到循环。

## 1 新的一包（`pack_new`）

1. 他把 PPT 拖进对话框，或者说「讲一下 X」。按周的课程，`next` 会提示这次是第几包、该用哪一周的课件。
   - 他给了文件：读一下，运行 `python3 -m tutormax materials local/<课程> add "<文件路径>" --kind slides`（是别的资料就换成对应的类型），用一句话告诉他认出了什么。
2. **先问这一包用什么语言讲**：「中文讲解，保留 English 术语」或「English」。
3. 运行 `python3 -m tutormax new-pack local/<课程> --language zh|en --label "<短名字>"`。短名字例如 `Week 7`、`P1.3 Quadratics`、`2023 Paper 1`。

## 2 定范围（`pack_scope`）

1. 读 syllabus 或考纲的对应小节、这一包的 slides，再看 `next --json` 的 `review_first`（学习档案算出的薄弱点）和 `deferred_candidates`（上一包暂缓的范围项）。
2. 给 2–3 个范围选项，每个一行，写清学什么、大概多长时间、为什么建议它。**一包最多 4 个目标**：一周内容多时，拆成几包，先问他这一包学哪几个。`review_first` 不为空时，至少一个选项要先复习这些点，并说出原因。把相关的 `deferred_candidates` 也提给他，等他选了才加入目标。最后一项留给「我自己写」。**由他决定**。
3. 按选定的范围列目标，编号，每条一句话，注明出处页码或小节，写进这一包 `scope.json` 的 `targets`（每条 `id`、`label`、`refs`）。
   - syllabus 和 slides 都登记了时，每条目标的 `refs` 两类都要写。
   - 自建课程可以对照外校公开课纲补缺口：只作建议，他同意了才加；外校的重点不等于本校考点。
   - 他明确说某项先不学，就把它写进这一包 `scope.json` 的 `deferred`，填唯一的 `id`、简短的 `label`、已登记资料的 `refs` 和学生原话 `reason`。这项原来在 `targets` 里时，把它移到 `deferred`。保存后重新运行 `next --card`，原样贴出暂缓数量和下一包可以接上的回执。
4. 他确认后运行 `python3 -m tutormax confirm-scope local/<课程>`。

`next` 显示 `stale` 时，告诉他哪里变了，重新核对资料、目标和暂缓项，再确认一次。

## 3 写教案和审查（`pack_lesson`）

- **子步 `write_lesson`**：先说「我在写教案，需要几分钟」。
  - **先摘原文**：把每条目标引用的原文小节逐字摘到这一包的 `SOURCES.md`，每段以 `## <目标 ID> · <来源 ID> <位置>` 开头。摘整个小节（标题、所有情形、条件、公式），不要只摘用得上的那几句。之后写教案和三位审查员都先读它，不再整本翻 PDF。这份文件只在本机，不进导出的 ZIP。
  - 讲法照 `local/<课程>/pedagogy/TEACHING_SKILL.md`（迁移来的旧课程也看 `pedagogy.md`）。
  - `review_first` 不为空时，`TEACHER.md` 开头先写 `## 开场复习`（不带 U 编号）：每个薄弱点一道小题，附依据。
  - `TEACHER.md` 的单元从 `## U1` 编号；每个单元按 `TEACHING_SKILL.md` 第 4 段写：开头的具体问题、怎么做（小数字逐步、每一步在干什么）、为什么（教具写在主线那一步：`〔教具 ID〕` 加文件名，下一行「读图」带两个以上具体数）、一般公式、易错点、单元末的诊断题或变式（`U2-v1`）。`PRACTICE.md` 从 `## Q1` 编号，`ANSWERS.md` 与之一一对应。
  - 每个单元的「来源」逐条写：`结论或公式 ← 来源 ID 位置`，一条结论一个出处，不要把几个来源并成一行；引用考试说明时连同它的适用条件一起写。
  - 说某部分「不考」「不用会」时，同一行要带出处标记，例如 `〔出处 S1 p.2〕`；找不到依据就不要这样说，`check` 会拦下没有出处的这类话。
  - 推导里每一步都要写出在干什么；换元、设新函数这类「想到」的步骤，先说为什么这样设。
- **子步 `request_reviews` / `fix_findings`**：按 `max-review` 做。对他说：「三位审查员会分别独立检查：一位对照原文看有没有漏讲、出处对不对，一位把每道题重新做一遍，一位假装成学生，看每一步推导能不能跟上。」
- 他选过 Manim、教案里有需要动起来的「看见」块：派动画制作员 `animator`，视频放在这一包的 `media/`。
- 完成标志：`python3 -m tutormax check local/<课程>` 显示 `PASS`。

## 4 导出（`pack_export`）

运行 `python3 -m tutormax pack local/<课程>`，告诉他 ZIP 在哪里。ZIP 里有教案、练习、图和视频、开课指令 `START.md`、课后报告格式；不含他的课件。

## 5 去聊天里上课（`pack_teach`）

先把导出的 ZIP 指给他：macOS 运行 `open -R "<ZIP 路径>"`，Windows 运行 `explorer /select,"<ZIP 路径>"`，让文件在访达或资源管理器里选中。然后告诉他：

1. 打开 ChatGPT 或 Claude 的网页或 App，新开一个聊天，把这个课程包传上去，再把里面「开课指令」的内容粘进去，就开始上课。
2. 下课时，上课的 AI 会输出一段「课后报告」。
3. 把**整段聊天记录**带回这里：导出、复制粘贴，或者截图都可以；课后报告一起带来。
4. 用其他 AI 上课也可以，但教学日志可能记不上。

想直接出下一包：回到第 1 节。

## 6 带回聊天记录（课后回流）

学习档案没开（`setup` 里 `learner` 是 `skipped`）：问他要不要打开，`python3 -m tutormax setup local/<课程> --done learner`；不要就只读一遍，说说你的观察，不写档案。

1. 把聊天记录原文存进这一包的 `feedback/` 文件夹，文件名写日期。
2. **逐轮读完整的聊天记录，给每一次作答打标签**。课后报告只作参考：它由另一个模型写，可能不全或不准，以聊天原文为准。
   - 哪些算作答：学生对练习题（Q 编号）、变式（`U2-v1`）或课中提问给出的答案。
   - 每次作答写：在第几轮（`turn`）、哪个单元（`unit`，这一包的 U 编号）、哪道题（`item`，课中提问写 `null`）、`result`（`correct`、`partial`、`wrong`）、是不是这道题第一次作答（`first_try`）、作答前给了几次提示（`hints`）、错误类型（`error_type`：`concept`、`procedure`、`arithmetic`、`sign`、`notation`、`reading`、`other`；答对写 `null`）、上课 AI 前一步用的讲法（`after`：`example`、`diagram`、`derivation`、`analogy`、`none`）、一句学生原话做证据（`evidence`）。
   - 学生说「懂了」「会了」：写进 `self_reports`，**不算作答**。
   - 看不清对错、或者找不到对应单元：不要猜，跳过这一次，最后告诉他跳过了哪几处。
   - 格式按 `docs/design/max-v2.md` 第 9 节，写成 `packs/<编号>/feedback/labels-<日期>.json`。
3. 运行 `python3 -m tutormax ingest local/<课程> packs/<编号>/feedback/labels-<日期>.json`。
   - 有条目被拒：照输出的说明改标注，再导入一次（重复导入不会重复计数）。
4. 运行 `python3 -m tutormax trace local/<课程>`，用两三句人话告诉他：哪些知识点掌握得好、哪些还不熟、哪天该复习。只说统计出来的事实，不评价人。
5. 说一句：「下一个包会先复习这些。」然后问他要不要现在出下一包。

## 7 随时改设置（个性化）

设置做完以后，学生只通过和你对话来个性化。向导写下的东西都能改，不要说「已经设置好了不能改」。

1. 先运行 `python3 -m tutormax settings local/<课程> show`，知道现在是什么。
2. 把他的话对应到设置，用一句话复述你要改什么，他说可以再改：

   | 他说 | 你做 |
   | --- | --- |
   | 「以后按 topic」「改回按周」 | `settings … set cadence topic` 或 `weekly` |
   | 「考试改到 6 月 10 日」「没有考试了」 | `settings … set exam_date 2027-06-10` 或 `none` |
   | 「以后默认用英文讲」 | `settings … set language_default en` |
   | 「加 Mathematica」「我用 MATLAB」「都不要了」 | `settings … set tools mathematica,other:"MATLAB"` 或 `none`（装软件按 `max-start` 第 6 步） |
   | 「不要做动画了」「做动画」 | `settings … set animator off` 或 `on` |
   | 「先别记学习档案」「重新记」 | `settings … set learner off` 或 `on`（关掉只是不再记，不删文件） |
   | 「换个讲法」「讲法里加一条…」 | 按 `max-pedagogy` 修改讲法，他确认后才生效 |
   | 「讲慢一点」「多给图」「例子用经济学的」这类没有对应设置的 | `settings … note "<他的原话>"`，以后每个包都会读到它 |

3. 改完用白话告诉他改了什么、从哪一包开始生效。命令会打印新的步骤卡片，原样贴出。
4. 他也可以自己改 `course.json` 或 `preferences.md`；下一条命令会检查，有错就照提示帮他改回。
