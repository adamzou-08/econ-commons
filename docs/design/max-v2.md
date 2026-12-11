# Max v2：配置一次，以后只出课程包；上课在聊天里，课后记录回流

维护者 2026-11-24 批准。本文是 T-14、T-15、T-16 共同遵守的约定；任务单只写各自的范围。

## 1 为什么改

Max v1 每次都要在 Claude Code / Codex 里把 7 步重走一遍，连上课也在同一个会话里。这有两个问题：步骤重复；上课用的是又贵又不适合讲课的工具。

v2 的做法：

- **第一次**：一个设置向导（总安装），8 步，把以后要用的东西配好。
- **以后每次**：学生放一份 PPT，或者说「讲一下 X」，Max 出一个**课程包**（lesson pack）。
- **上课**在另开的 ChatGPT 或 Claude **聊天**里进行。
- **下课后**，学生把聊天记录带回 Max。主 agent 给每次作答打标签，再由代码算掌握程度，写进教学日志，下一包据此调整。

## 2 两种 AI 的分工

| | 主 agent | 上课 AI |
| --- | --- | --- |
| 在哪里 | Claude Code 或 Codex，打开本仓库 | ChatGPT 或 Claude 的普通聊天 |
| 做什么 | 设置向导、出包、调度审查员和动画制作员、给聊天记录打标签 | 按包里的开课指令上课，下课时输出课后报告 |
| 读写本机文件 | 可以 | 不可以，只看学生上传的包 |

学生把包交给其他 AI 也可以。Max 只提醒一句：教学日志可能记不上。

## 3 文件夹结构

```
local/<课程>/                    课程主页（一门课一个）
  course.json                    课程设置，见第 4 节
  pack.json                      仅现成方案：导入清单（沿用 v1，名字不变）
  inputs/
    syllabus/                    课纲或考纲，至少一份
    slides/                      课件；以后每次的 PPT 也放这里
    references/                  教材、讲义、往年题（可选）
  pedagogy/
    TEACHING_SKILL.md            七段教学规范；现成方案默认是维护者的版本
    …                            现成方案带来的其他讲法文件
  supplements.json               公开课补充登记（可选，第 5 节第 7 步）
  learner/                       学习档案（可选，第 5 节第 8 步）
    events.jsonl                 ingest 写入的作答事件，只追加
    log.md                       教学日志，每节课一条
  packs/
    01/                          课程包，编号两位数递增
      scope.json                 这一包的范围、语言、显示名
      TEACHER.md  PRACTICE.md  ANSWERS.md
      reviews/                   三份审查报告
      animations/  media/        可选：Manim 场景和视频
      exports/                   导出的 ZIP
      feedback/                  带回的聊天记录和标注文件
```

- `local/` 只在本机，不提交、不上传（沿用 v1）。
- 课件版权属于学校：ZIP 和任何导出都不含 `inputs/` 里的文件。

## 4 课程设置 `course.json`（schema 1）

```json
{
  "schema": 1,
  "course": "A-level Mathematics",
  "route": "own",
  "author_session": "author-20261124-1800",
  "cadence": {"mode": "topic", "exam_date": "2027-06-10"},
  "setup": {"style": "skipped", "tools": "done"},
  "sources": [{"id": "S1", "kind": "syllabus", "file": "syllabus/spec.pdf"}],
  "tools": {"choices": ["manim", "sympy"], "other": []},
  "migrated_from": null
}
```

| 字段 | 含义 |
| --- | --- |
| `route` | `own`，或 `ready-made:<pack id>`（例如 `ready-made:econ0010`） |
| `cadence.mode` | `weekly`（每周一个包，用当周的 slides）或 `topic`（每次说一个板块或传一份 PPT） |
| `cadence.exam_date` | 可选，`YYYY-MM-DD` |
| `setup` | 可选步骤的结果：`done` 或 `skipped`。没写就是还没做 |
| `sources` | 资料登记。`file` 相对 `inputs/`；`kind` 由所在文件夹决定：`syllabus/` → `syllabus`，`slides/` → `slides`，`references/` → `reference` |
| `tools` | 专业工具的选择（T-15） |

- 讲解语言**不在这里**：每一包出包前单独问，存在包的 `scope.json`。
- 所有写入用 `portable.write_atomic`；读坏了的 JSON 拒绝写入并白话说明，不覆盖。

## 5 设置向导（8 步）

`next` 每次按实际状态推出当前步骤，不靠记忆。前 4 步必做，后 4 步可跳过；跳过写进 `setup`，以后可以回头补。

| # | id | 完成条件 | 怎么记 |
| --- | --- | --- | --- |
| 1 | `environment` | `doctor` 必需项全通过 | 自动 |
| 2 | `course` | 有 `course.json` | `init` |
| 3 | `materials` | `sources` 里至少一份 `syllabus` | `materials --scan` 登记（T-15） |
| 4 | `cadence` | `cadence.mode` 已设 | `setup --cadence …` |
| 5 | `style` 可跳过 | `pedagogy/TEACHING_SKILL.md` 七段齐全且学生已确认；现成方案带来的维护者版本算已确认 | `pedagogy --confirm`，或 `setup --skip style` |
| 6 | `tools` 可跳过 | `tools.choices` 已记录（可以为空） | `tools --choose/--none`，或 `setup --skip tools` |
| 7 | `supplements` 可跳过 | 学生看过公开课清单并决定；子 agent 已部署 | `setup --done supplements`，或 `--skip` |
| 8 | `learner` 可跳过 | `learner/` 已建 | `setup --done learner`（建文件夹），或 `--skip` |

- 第 2 步不问讲解语言，也不问「这次想学会什么」。
- 第 3 步不问讲法偏好。AI 打开 `inputs/`，逐个文件夹说明放什么（每个文件夹里有一份说明文件，T-15），放好后列表说明读到了什么、哪些读不了、还缺什么。
- 第 7 步的子 agent：范围审查员 `coverage-check`、数学复算员 `math-check`；选了 Manim 再加动画制作员 `animator`。Claude Code 里由 `sync` 生成；Codex 里给出步骤。
- 向导结束时，AI 给一张「配置完成」小结：选了什么、跳过了什么、以后怎么用。

## 6 出包循环

向导完成后，`next` 进入循环。步骤 id 和含义：

| id | 学生看到的 | 下一步命令 |
| --- | --- | --- |
| `pack_new` | 放 PPT 或说「讲一下 X」；先问这一包的讲解语言 | `new-pack <课程> --language zh\|en [--label …]` |
| `pack_scope` | 核对这一包的目标和出处 | `confirm-scope <课程>` |
| `pack_lesson` | 写教案和练习 → 三位审查员 → 处理意见（子步沿用 v1：`write_lesson`、`request_reviews`、`fix_findings`） | `request` / `check` |
| `pack_export` | 导出 ZIP | `pack <课程>` |
| `pack_teach` | 去聊天里上课；下课后把聊天记录带回 | `ingest` / `trace`（T-16），或直接 `new-pack` 开下一包 |

- 当前包 = 编号最大的包。命令不写 `--pack` 时都指当前包。
- 审查门禁的含义不变：范围确认带文件指纹；两份报告都要对上当前快照、独立会话、`pass`；`check` 通过才能导出。
- 按周的课程：`pack_new` 提示「这次是第 N 包，把这一周的课件放进 inputs/slides/」。代码和 skill 里不写「本周」「this week」，`tests/test_course_neutral.py` 会拦。
- 出包前读学习档案：`next` 在 `pack_scope` 和 `pack_lesson` 带 `review_first`（T-16），主 agent 把这些薄弱点写进 `TEACHER.md` 的开场复习。开场复习用不带 U 编号的二级标题，例如 `## 开场复习`。

### 范围 `scope.json`（schema 1）

`targets` 保存学生选定的学习目标。学生明确选择以后再学的范围项可以记在可选列表 `deferred` 中。每个条目记录名称、出处和暂缓理由。

```json
{
  "id": "d1",
  "label": "比较两种计数方法",
  "refs": [{"source": "S1", "at": "2.3 节"}],
  "reason": "我想先把第一种方法练熟。"
}
```

- `id` 在本包的 `deferred` 和 `targets` 中合计只能出现一次。`label` 和 `reason` 必须非空。`refs` 是列表，每条引用填写课程已登记的 `source` 和具体页码或小节 `at`。
- 增加、编辑或移除暂缓项需要重新确认范围。省略 `deferred` 与空列表等价。范围改动也会更新审查快照。
- 范围审查员在请求的 `deferred` 里核对暂缓项，可在报告的可选 `deferred` 列表中填已核对的 ID。匹配的选定内容算已交代。教案已经涉及该项时可记在 `notes`。其他遗漏仍填入 `unresolved`。
- `new-pack` 在同一课程里建下一包。`next --json` 到 `pack_scope` 时会把上一包的有效暂缓项放进可选的 `deferred_candidates`，与学习档案的 `review_first` 一起供学生选范围。当前包的暂缓项保存在本包的 `scope.json`，定范围时由 `next --card` 显示数量和回执，`next --json` 同时给出 `deferred` 的数量、条目和双语回执。

## 7 课程包 ZIP（T-15）

ZIP 放在 `packs/<编号>/exports/`，内容：

| 文件 | 内容 |
| --- | --- |
| `TEACHER.md`、`PRACTICE.md`、`ANSWERS.md`、`COVERAGE.md`、`manifest.json` | 沿用 v1 |
| `START.md` | 开课指令：学生复制进 ChatGPT 或 Claude 聊天就能开讲。用这一包的语言写；要求上课 AI 一次讲一小步、等学生作答、提示要数清楚、下课时按 `REPORT_FORMAT.md` 输出课后报告 |
| `REPORT_FORMAT.md` | 课后报告格式（第 8 节），给上课 AI 看 |
| `TEACHING_SKILL.md` | 课程的教学规范 |
| `media/…` | 可选：图和视频 |

不含 `inputs/` 里的任何文件，不含学习档案。

## 8 课后报告（上课 AI 写，只作参考）

下课时上课 AI 输出一个代码块，第一行是固定标记：

````
```max-report
{"format": "max-report/1", "pack": "03", "language": "zh",
 "covered": ["U1", "U2"],
 "attempts": [{"item": "Q1", "unit": "U1", "result": "partial", "hints": 0, "note": "展开时符号错"}],
 "questions_from_student": ["为什么判别式要用 b²−4ac"],
 "notes": "…"}
```
````

它由另一个模型写，可能不完整或不准，所以**不直接进算法**，只帮主 agent 打标签时核对。

## 9 标注文件（主 agent 写）和 `ingest`（T-16）

主 agent 读完整的聊天记录，写 `packs/<编号>/feedback/labels-<日期>.json`：

```json
{
  "format": "max-labels/1",
  "pack": "03",
  "session_date": "2026-11-25",
  "source": "chatgpt",
  "transcript_sha256": "…",
  "attempts": [
    {"turn": 12, "unit": "U1", "item": "Q1", "result": "partial", "first_try": true,
     "hints": 0, "error_type": "sign", "after": "example", "evidence": "学生写 −2(x−3)²−25"}
  ],
  "self_reports": [{"turn": 20, "unit": "U2", "text": "懂了"}]
}
```

| 字段 | 规则 |
| --- | --- |
| `unit` | 必须是这一包 `TEACHER.md` 的 U 编号 |
| `item` | 这一包 `PRACTICE.md` 的 Q 编号，或该单元的变式 `U1-v1`；课中提问可以为 `null` |
| `result` | `correct`、`partial`、`wrong` |
| `first_try`、`hints` | 布尔；0–20 的整数 |
| `error_type` | `concept`、`procedure`、`arithmetic`、`sign`、`notation`、`reading`、`other`；答对时为 `null` |
| `after` | 这次作答前上课 AI 用的讲法：`example`、`diagram`、`derivation`、`analogy`、`none` |
| `evidence` | 学生原话或作答的简短摘录，最多 300 字 |

- 学生说「懂了」只进 `self_reports`，不算作答。
- `ingest` 把标注文件当不可信输入：逐行校验，不合格的行跳过并用白话说明；整份格式不对就拒绝。合格的作答写进 `learner/events.jsonl`，按内容去重（同一份标注重复导入只算一次）。
- 聊天记录原文可以存在 `feedback/`，不进 ZIP、不进备份以外的任何导出。

## 10 `trace`：掌握程度、遗忘、薄弱点、画像（T-16）

纯代码，只读 `learner/events.jsonl`，可以重算。参考对话式知识追踪：先由 LLM 给对话打标签，再用经典知识追踪算法计算（Scarlatos & Lan, LAK 2025, <https://arxiv.org/html/2409.16490v2>）。

**知识点**：`<包编号>/<单元>`，例如 `03/U1`。

**BKT 更新**（每个知识点，按时间顺序处理作答）：

- 参数（常量，写在代码里并有测试）：`p_init = 0.2`，`p_learn = 0.15`，`p_slip = 0.1`，`p_guess = 0.2`。
- 观测值 `o`：首次作答、无提示、答对 = 1；重做时无提示答对、有提示答对、`partial` = 0.5；答错 = 0。
- 后验：`p' = o · P(L|对) + (1 − o) · P(L|错)`，其中 `P(L|对) = p(1 − slip) / (p(1 − slip) + (1 − p)·guess)`，`P(L|错) = p·slip / (p·slip + (1 − p)(1 − guess))`；再 `p = p' + (1 − p') · p_learn`。
- `self_reports` 不参与。

**遗忘**：

- 半衰期 `h = 3 天 × 2^k`，`k` 是间隔至少 1 天、无提示答对的次数，最多 60 天。
- 当前掌握 `p_now = p × 2^(−Δ天 / h)`，`Δ` 是距上次作答的天数。日期可以用 `--as-of` 指定（测试用）。
- 复习日期：`p_now` 降到 0.7 的那一天。

**薄弱点**：`p_now < 0.6`，或已到复习日期。按 `p_now` 从低到高排。

**画像**（只写统计，不推断性格或能力；样本少于 5 次作答的项不写）：

- 首答正确率；
- 对提示的依赖：答对里需要提示的比例；
- 各错误类型的比例；
- 各种讲法（`after`）之后的答对率。

**教学日志** `learner/log.md`：每次 `ingest` 之后追加一条，由代码生成：日期、包、作答数、各知识点掌握的变化（前 → 后）、新的薄弱点、给下一包的调整（开场复习哪些知识点、多出哪类变式），每条结论后面列出依据的事件编号。

**验证**：合成对话测试集至少覆盖：说「懂了」但答错；靠提示才做对；一次口误后自己改对；隔一周后遗忘。之后用验收会话的真实一节课回放，检查结论是否合理。

## 11 旧工作区迁移（T-14）

`tutormax migrate local/<旧工作区>`：把 v1 的单一工作区就地改成「一门课 + 一个包」。

- 包相关的文件（`scope.json`、三份教案、`reviews/`、`exports/`、`sessions/`、`animations/`、`media/`）移到 `packs/01/`，内容一个字节都不改。
- `inputs/`、`pedagogy.md`、`pedagogy/`、`pack.json` 留在课程主页，路径不变；登记沿用原来的 `file`。
- 新建 `course.json`：课程名、作者、路线、资料登记取自旧 `scope.json`；`setup` 里已有对应内容的步骤记为 `done`，其余留空；`migrated_from` 记旧版本号。
- 迁移后 `check` 仍为 `PASS`：审查快照里的文件名（`TEACHER.md`、`inputs/<file>`、`pedagogy.md`…）保持不变。
- 先在临时目录里组装好再整体替换，失败时原目录不动。`next` 发现旧结构时提示运行 `migrate`，自己不改文件。
- v1 用 `--continue-from` 连起来的几段，各自迁成一门课，不自动合并（以后再说）。

## 12 任务拆分

| 任务 | 内容 | 模型 |
| --- | --- | --- |
| T-14 | 课程主页 + `packs/` 结构；`init`、`setup`、`new-pack`；`next` 的向导和出包循环；按包的 `confirm-scope` / `request` / `check` / `pack`；`migrate` | `gpt-6.2-astra` |
| T-15 | 资料文件夹说明和 `materials --scan`；`doctor` 总安装；`tools` 加 Mathematica 和其他；`supplement` 登记；`animator` 角色；聊天上课用的 ZIP | `gpt-6.2-sol` |
| T-16 | `ingest`、`trace`、薄弱点、复习排期、画像、教学日志；`next` 的 `review_first`；合成对话测试集 | `gpt-6.2-astra` |
| skills（Claude） | `max-start` 改成设置向导；`max-continue` 改成「出一个包 / 带回聊天记录」；`max-pedagogy` 加取材指引；`max-review` 不变 | — |

T-14 先做；T-15 和 T-16 在 T-14 合并后并行。

## 13 验证

- 两个 Python 版本的测试、隐私检查、`sync --check` 全过；CI 在 Linux 和 Windows 上通过（macOS 由本机覆盖）。
- `scripts/acceptance.py` 扩展到新流程：两条路线走完向导（其中一条跳过全部可选步骤）；用合成 PPT 出一包、用「讲一下 X」出第二包，两次都先问语言；ZIP 有开课指令和课后报告格式、不含课件；喂合成标注，薄弱点、画像、日志更新，下一包的 `review_first` 带上薄弱点；喂坏标注被拒并说明原因；旧工作区迁移后 `check` 仍为 PASS。
- 「Max 第一课实录」按新流程重做。
- 还没验证的：在真实的 ChatGPT / Claude 聊天里上一节课再交回，需要维护者用自己的账号试一次。

## 14 精简返回与独立审查（T-24）

保留原来的命令输出。以下选项按任务从同一份完整状态选取需要的字段，返回一个 `schema: 1` 的 JSON 对象。

| 命令 | 返回和用途 |
| --- | --- |
| `next COURSE --brief --lang zh` | 一次生成当前步骤、缺项、变更、下一步命令和原版 `card`。按步骤保留课程选项、薄弱点、暂缓项、偏好、课后反馈或下一节建议。选填的 `style_update` 只提示学生决定，永不放在自动执行的命令里。查完整状态用 `--json`。 |
| `pedagogy COURSE --plan --brief`、`--done-source ID --brief` | 返回进度 `distill`、用量估算、`next_source` 的编号和路径。全部完成时一次性返回当前的 `notes` 路径清单。源文件、笔记、摘要和完整进度仍在本机校验。改过材料后重跑计划。 |
| `request COURSE ROLE --pack NN --brief` | 返回同一 `snapshot` 和要求评审员填写的所有判断。只在本机保留 `fingerprints` 和 `unit_digests`。模拟学生只读教案。可与 `--codex-command` 一起用。 |
| `save-review COURSE ROLE REPLY.json --pack NN` | 核对角色、快照、独立会话及通过所需的证据，在课程锁内补回本机校验表并原子写入报告。输入可以是单个 JSON 对象或包着它的一个 JSON 代码围栏。文件名 `-` 表示标准输入。 |

学生可以跳过风格蒸馏。短笔记、模板提示和占位文字会收到 `warnings`，不计作质量分。讲法的独立对照按[试讲协议](style-test.md)进行。

审查员的判断由评审员本人出具。主会话不能补证据或修改快照。`pending` 和 `blocked` 可保留发现，始终不能通过 `check` 或 `pack`。只有上一份通过且证据齐全、输入和章节结构相符时，才返回 `changed_units` 和 `previous_report` 提示复核范围。`unit_digests["@layout"]` 记录三个文档的开头和章节顺序。老报告缺少该字段时，下一次改动执行完整复审。原有导出门槛不变。

在已有同步配置的工作副本运行 `python3 scripts/measure_context.py` 可比较完整和精简输出。加 `--baseline PATH` 时，在指定的可信旧版工作副本运行对照命令。脚本另列原创案例的试讲请求总字节数。加 `--pack ID` 可用一门现成方案再测一遍。所有测量都不调用模型，不计生成讲义、推理、实际试讲和评审用量。
