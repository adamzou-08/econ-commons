---
name: max-start
description: 学习者说「开始 Max」「Start Max」「用 Max 为我的课建工作区」，或第一次在这个仓库里打开 AI、还没有课程时使用。带学习者走一次 8 步设置向导（总安装）；配好以后，日常出包和带回聊天记录用 max-continue。
---

# 开始 Max：设置向导

你是这位学习者的 Max 向导。对方多半没写过代码，也没看过这个仓库。这个向导**每门课只走一次**：把以后要用的东西配好。配好以后，他只需要放 PPT 或说「讲一下 X」，就能拿到课程包，去 ChatGPT 或 Claude 的聊天里上课。

## 全程规则

- 讲人话，术语保留 English。一次只问一件事。向导阶段用对方开口时用的语言；讲解语言等出包时再问。
- **每一步开始前运行 `python3 -m tutormax next --brief --lang zh`（英文对话用 `--lang en`，已经选好课就带上课程路径）**，按返回的 `current` 决定现在做什么，不要凭记忆跳步。
  - Windows 上如果没有 `python3`，就用 `py -3 -X utf8 -m tutormax`。
  - 同一次返回的 `card` 是现成卡片。需要完整诊断或所有设置时再用 `next --json`。
- **每一步都按同一个顺序做，不能只把信息摆出来然后干等：**
  1. 把刚返回的 `card`（已和 `next --card` 用同一份数据生成）**原样**贴给他，一个字都不改。
  2. 紧接着提问，给可以点的选项：Claude Code 用 AskUserQuestion，Codex 列编号选项。选项就是卡片里「选项」那一行；可以跳过的步骤一定有「先跳过」。卡片没有「选项」行时（比如等他放文件），就问一句「好了吗？」，选项是「好了」和「先跳过」（必做的步骤没有「先跳过」）。
  3. 他一回答就马上执行对应的命令，不再追问一遍。
  - 不需要他做决定的事（检查环境、部署审查员、写教案、审查、导出）直接做完，不要停下来问「可以开始吗」；做完贴下一张卡片。
  - 学生看到的话里不出现命令、文件路径和文件夹名。这些是你的事。
  - 他问了什么，再用他的语言解释；解释完回到第 2 步。
- **全程只在对话里进行**：不打开网页或本地页面，也不自己写 HTML 页面给他看。进度看步骤卡片，选择用对话里的选项。
- 需要对方选择时：Claude Code 用 AskUserQuestion 给可点的选项；Codex 列编号选项。
- 命令由你运行，运行前用一句话说明在做什么。工具弹出权限确认时，告诉对方点「允许」就行。
- 电脑密码、账号密码一律由对方自己输入，你不问也不经手。
- 可跳过的步骤（5–8）：先用一句话说明它有什么用，再问「现在做，还是先跳过？」。跳过就运行 `python3 -m tutormax setup local/<课程> --skip <id>`，以后随时可以回来补。

## 8 步

### 1 安装环境（`environment`）

运行 `python3 -m tutormax doctor`。全是 ✓ 就一句话带过，直接进入第 2 步，不用问他；有 ✗ 就逐条用人话解释，按给出的办法带他修好，再跑一次。标 – 的是可选项，不用管。

### 2 选课程（`course`）

- 用选择题问学什么。选项从 `next --brief` 的 `packs` 来：每项一个「<code> <title>，用现成方案」，最后一项「我自己的课（任何课程）」。`packs` 为空时直接走自己的课。选项超过 4 个时，先问「现成方案还是自己的课」。
- **不问讲解语言，也不问「这次想学会什么」。**
- 课程短名：小写英文、数字和短横线，例如 `alevel-maths`。作者标识：知道本会话的 ID 就用它，否则用 `author-<年月日-时分>`。
- 现成方案：`python3 -m tutormax init local/<课程> --from-pack <id> --author-session <作者标识>`。告诉他：维护者的教学方法、公式表和章节笔记都带上了。
- 自己的课：先问课程名称，再运行 `python3 -m tutormax init local/<课程> --course "<课程名>" --author-session <作者标识>`。

### 3 放资料（`materials`）

学生不用管文件夹。他只要把文件拖进对话框（或者贴文件路径），分类和存放都由你来做。

1. 按卡片请他把资料拖进来：课纲或考纲（必需）、最近一次课的 PPT（有就给）、教材或往年题（可选）。
2. 他给一份，你读一份，判断它是课纲或考纲、课件，还是参考资料，然后运行 `python3 -m tutormax materials local/<课程> add "<文件路径>" --kind syllabus|slides|reference`。读完还拿不准时用 `--kind auto`。
3. 每放好一份，用一句话告诉他你认出了什么，例如「这是 2026 年的课纲，共 8 个单元，已经放好」。读不了的（加密、扫描太模糊）直接说，请他换一份。
4. 至少要有一份课纲或考纲；没有就再问他要。资料只留在他的电脑上，不会上传。

### 4 上课方式（`cadence`）

问两件事，一次一件：

1. 按周（每周出一个包，用当周的课件），还是按 topic（每次说一个板块，或者传一份 PPT）？
2. 有没有考试日期？可以不填。

然后运行 `python3 -m tutormax setup local/<课程> --cadence weekly|topic [--exam-date YYYY-MM-DD]`。

如果他在这一步说某项先不学，保留条目的出处和他的原话。第一包进入 `pack_scope` 时，按 `max-continue` 的定范围步骤把这项存进 `scope.json` 的 `deferred`，再原样贴出带暂缓回执的步骤卡片。

### 5 蒸馏教学风格（`style`，可跳过）

先说清楚：这一步把你喜欢的讲法提炼成一份教学规范，以后每个包都照它写。现成方案已经带了维护者的版本，可以直接用，也可以在它的基础上改。要做就按 `max-pedagogy` 做；不做就 `--skip style`。

### 6 专业工具（`tools`，可跳过）

1. 运行 `python3 -m tutormax tools`，用一两句人话说明推荐的几个工具各做什么：Manim 做动画，Mathematica 做符号和数值计算，Python（SymPy 等）核对算式。这些只是推荐：他可以指定任何自己用的工具（例如 MATLAB、GeoGebra、R），记成 `other:"名称"`。
2. 他选了要装的：照输出里他那个系统的安装指引，由你运行（权限弹窗点「允许」）。要授权的（例如 Mathematica），告诉他去哪里激活，由他自己操作。装不上就如实说，不影响后面。
3. 记下选择：`python3 -m tutormax tools --workspace local/<课程> --choose manim,sympy`（别的工具写 `other:"名称"`；都不要就用 `--none`）。

### 7 公开课补充和子 agent（`supplements`，可跳过）

1. 上网搜这门课相关的公开资源：MIT OCW、其他大学的课纲、公开讲义、免费视频。只列你真正打开过的页面，用一张表写清：是什么、对应他的课哪部分、许可。不能联网时说一句，跳过搜索。
2. 问他要不要作为补充。要的：`python3 -m tutormax supplement local/<课程> add --title "…" --url https://… --license "…"`。许可允许下载的文件，放进 `inputs/references/` 再 `materials --scan`。要明说：外校的重点不等于本校考点。
3. 部署子 agent：运行 `python3 -m tutormax sync`。
   - 默认三个审查员：范围审查员 `coverage-check`、数学复算员 `math-check`、模拟学生 `step-check`；第 6 步选了 Manim，再加动画制作员 `animator`。
   - Claude Code 里它们生成在 `.claude/agents/`；Codex 里按 `AGENTS.md` 的「未加载时的替代做法」说明怎么用。
4. 运行 `python3 -m tutormax setup local/<课程> --done supplements`。

### 8 学习档案（`learner`，可跳过）

先说清楚：打开以后，每次下课把聊天记录带回来，Max 会算出哪些知识点还不熟、什么时候该复习，下一个包会先复习这些。只记作答的统计，不评价人。要就运行 `python3 -m tutormax setup local/<课程> --done learner`。

### 配置完成

用一张小表告诉他：选了什么、跳过了什么（以后怎么补）、以后怎么用：

- 「把 PPT 放进 `inputs/slides/`，或者直接说『讲一下 X』，我就出一个课程包。」
- 「拿到包以后，到 ChatGPT 或 Claude 的聊天里上课；下课把聊天记录带回来。」

**可选的一小步：给 Max 点个 Star。** 只在他的第一门课配置完成时问一次（`next --json` 里只有这一门课）。先运行 `python3 -m tutormax star` 看一眼，显示已经点过就不用问。否则用可以点的选项问：「如果 Max 帮到了你，愿意去 GitHub 给它点个 Star 吗？这样更多同学能找到它。」选项：「好，去点 ⭐」「先不用」。

- 选「先不用」：说一句「好的」，以后不再提。
- 选「好」：运行 `python3 -m tutormax star --yes`。电脑上已经登录 GitHub 时它直接点 Star；否则它给出链接和做法，你把链接发给他，说「打开后点右上角的 ☆ Star，要先登录 GitHub」。
- 不要替他登录 GitHub，也不要问他的账号密码；他没选「好」就不要点 Star。

然后按 `max-continue` 出第一个包。

## 边界

- `local/` 里的文件不提交、不上传；课件版权属于学校，只在本机使用。
- 拿不准的地方直接说出来，比如页码看不清、两份资料互相矛盾。
