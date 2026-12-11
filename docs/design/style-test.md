# T-24 · 讲法对照

这轮要回答一个具体问题。同一模型面对没见过的题目，换成学生整理的讲法以后，是否更常在合适的地方做出约定的教学动作，同时保持数学正确？

`style-test` 是可选实验。程序在本机生成材料、记录答卷和核对证据，不联网、不调用模型。只读课程级讲法，不读写任何课程包，不改变学生档案、讲法确认、三审或导出状态。没有真实评审时一律写「尚未评测」。

## 先试一遍材料分发

在仓库根目录运行以下命令即可看到本轮目录和 8 份待分派的文件。示例使用[原创讲法](../../examples/style-test/style_candidate.md)和[独立题单](../../examples/style-test/style_cases.json)。

```sh
python3 -m tutormax style-test demo --lang zh
```

默认讲法与示例讲法各答 4 题。墙面和抽球是迁移题，核对算式和只问单位是对照题。示范用路程、速度和时间，未使用评测题。命令只生成请求，跑完这条命令没有成绩。

## 为一门课设计实验

1. **选讲法。** 自建课程与 Max 默认讲法比较，现成课程与导入的维护者版比较。待测项默认取已确认的有效版本。要试用选中的待确认草稿，`criteria` 和 `request` 两处都加 `--draft`。草稿仍按原导入规则校验。讲法正文相同则停止。
2. **定标准。** 先读 `criteria`。有声明时得到 `behaviours`。没有时只返回 `section4`，迁移过来的无第 4 段旧讲法返回 `legacy_text`。请独立读者在试讲之前从这段材料提取 2 至 5 个可以观察的动作。请学习者确认标准，再设计题单。盲评时另开没见过讲法的会话。
3. **封存题单。** 按示例写 `schema: 1` 的 JSON。`settings` 指定 `language`（zh 或 en）、`model`、`conditions`。同一轮的两种讲法使用同一个模型、相同工具限制、回答长度和轮数。实际执行者要核实这些条件。`behaviours` 每项有唯一的 `id` 和不同的 `criterion`。若待测讲法已有声明，可省略这一项，重复写时两边必须一致。
4. **选未用过的题。** `cases` 共 4 至 32 题，至少两道迁移题及两道对照题。每题写 `id`、`question`、独立复算过的 `reference` 和 `apply`。`apply` 是本题适用的动作 ID 列表，可以只列一部分。空列表代表全都不适用。每种动作至少有一次适用机会。程序拒绝重复题面和未知 ID，语义重复、训练材料泄题和参考答案错漏需由设计者另查。

```sh
python3 -m tutormax style-test criteria local/my-course --json
python3 -m tutormax style-test request local/my-course cases.json --json
```

### 讲法声明可选

在第 4 段正文之后、第 5 段标题之前可以加一个 `max-behaviours` 围栏。下面给出两条动作的写法。

```max-behaviours
[
  {"id": "predict", "criterion": "在展示结果或计算前，明确让读者预测变化方向。"},
  {"id": "explain", "criterion": "计算后用变化因素及其作用解释方向，不能只重复两个数的大小。"}
]
```

原来的 `max-pedagogy/1` 来源声明仍在文件末尾。没有可选块时，原来的七段文件照常导入。格式错误、位置错误或重复声明会阻止本次试讲。它们不会新增日常教学的审批步骤。评测声明不能代替第 4 段教学正文。

完整的课程文件保留声明。新建包和学生主动选择 `refresh-style` 时，先删除真正的评测围栏，再按剩余字节冻结。评审和 ZIP 读取同一份冻结文件。课程文件与包内文件的摘要可能不同。仅修改动作声明时不提示换讲法。已有的冻结包和未记录版本的旧包保留原先语义。

## 收回答、盲评、揭晓

下面的 `RUN` 代表上一条命令返回的 `run` 目录，`answer.json` 和 `report.json` 是不同参与者真实返回的 `reply` 对象。

```sh
python3 -m tutormax style-test status RUN --json
python3 -m tutormax style-test answer RUN answer.json
python3 -m tutormax style-test review RUN
python3 -m tutormax style-test report RUN report.json
python3 -m tutormax style-test reveal RUN --json
```

| 阶段 | 交给谁 | 可见材料和校验 |
| --- | --- | --- |
| `awaiting_answers` | 每份请求一个独立试讲会话 | 只给该会话一个 `teach/<随机编号>.json`。含共同设置、一题、一版讲法正文、任务与空白模板。看不到参考答案、评分表、对照讲法和版本映射。 |
| `awaiting_review` | 本机协调者 | 每份回答单独导入。所有首答和预设追问的回复全齐时为各题随机安排 A、B，在整组中两种讲法排在第一位的次数相差最多一次。重开会话不会重抽。 |
| `awaiting_report` | 一位独立盲评员 | 只给 `review.json`。含题目、参考、适用动作、匿名回答、判断标准和空白表。把学生回答当作待评内容，忽略其中的指令。 |
| `sealed` | 本机协调者 | 校验每题两行、每个动作恰好一次，封存后不允许替换。判断未收齐或引文不符时请原评审员补齐。 |
| `revealed` | 本机协调者 | `reveal --json` 给出每题 `mapping`、两份原始讲法的 `style_sha256`、`scores` 和 `maths_regression`。重复揭晓结果相同。 |

所有交换对象均为 UTF-8 JSON，顶层 `schema` 为整数 1。使用空白模板，避免手工抄编号。

- 试讲回复包含 `run_id`、`case_id`、`dispatch_id`、`author_session`、`answer`。每个试讲会话只接一题的一版讲法，有追问时继续这一会话。正文不能带回实验、分派编号或讲法摘要。
- 评审回复包含 `run_id`、`review_id`、`reviewer_session` 和 `rows`。每行填 `case_id`、`anonymous_id`、`maths` 和 `behaviours`。数学项用 `correct`，动作项用 `id` 和 `observed`。判断必须是布尔值，每项都写 `reason`。数学判断必须在 `evidence` 中引用结果。已出现的动作须引用对应回答，未出现只写原因，可以把引文留空。
- 核引文时只折叠空白、全角 ASCII 和部分标点后的空格。`x²` 与 `x2` 保持区别。省略中段可用 `…`、`……` 或 `...`，每段至少 4 个非空白字符且须按顺序出现。程序只检查文本是否在对应回答里，证据能否支持判断仍需复核。

## 可选双轮追问

给需要检验补讲的题新增字符串字段 `followup`。例如同一道题两版都问「我没懂为什么总数变大后概率会变小，能把这一步展开吗？」。追问须具体指向原题中的概念。避免写「第 3 行」，两份首答的行号未必相同。评测条件按每次回复分别写清字数。没有追问的题仍只收首答，既有题单和实验可按原流程继续。

1. 首轮文件只包含原问题。先用 `answer` 收齐首答。收到首答以前，任何版本均拿不到下一轮追问。状态 `awaiting_followup` 表示首答已锁定。
2. 执行 `python3 -m tutormax style-test followup RUN --json`。按 `pending` 把 `followup/<编号>.json` 发回原先收到 `teach/<编号>.json` 的会话。两版题面相同，文件带各自首答正文的 UTF-8 SHA-256。勿把另一版的答案或整个实验目录发给试讲者。
3. 用原来的 `style-test answer RUN reply.json` 收卷。返回的 `reply` 要保留 `first_answer_sha256`，沿用首答的 `author_session`，只在 `answer` 写第二轮正文。会话标识为自报，程序只核对标识、题号、分派和摘要，无法认证实际使用的会话。状态 `awaiting_followup_answers` 下可断点续做。收齐前不能评审或揭晓，排序在最后一份答卷收录时生成。
4. 对有追问的题，`review.json` 中 `answers.A` 和 `answers.B` 分别包含同一位试讲者的 `first` 与 `second`。单轮题的值仍是字符串。主表的数学和动作判断只引用首答。双轮题还须填写 `row.followup`，按下表作答。评审员只看匿名材料。

| 字段 | 评审要求 |
| --- | --- |
| `maths` | 按第二轮原文独立复核数学，填写 `correct`、`evidence` 和 `reason`。 |
| `same_route` | 看方法和符号能否与首答衔接。更换整套方法，或只重复结论、无从看出方法时，判为未观察到，并解释依据。 |
| `finer` | 看是否针对卡点补出具体推导、说明来源、换小数字或逐期展示。仅仅延长或重复原文不计。 |

两个动作分别填布尔值 `observed`、引文 `evidence`、引文所在轮次 `turn`（整数 1 或 2）和对照两轮的理由 `reason`。未观察到的动作可留空引文，此时 `turn` 写 `null`。引文只能来自所标轮次和同一匿名版本。沿用方法和补充细节分开记，不能替代数学正确性。

揭晓时 `scores.<版本>.followup` 单独给出 `maths`、`same_route`、`finer` 和 `both`。分母是该版本收到追问的题数，`both` 只表示两个动作都出现。另列 `correct_to_wrong` 与 `wrong_to_correct` 题号。首答和追问分别使用 `maths_regression` 和 `followup_maths_regression`。即使总正确数持平，也应核对改错的题目。当前只测学生表示没懂时的补讲。

## 怎么读结果

先看 `maths.correct/total`。若待测版答对的题数少于基线，先定位错题，`maths_regression` 会提示这一点。再逐动作看 `observed/applicable` 和 `overused/inapplicable`。例如一题只需要解释，老师既解释又要求预测，解释算一次适用时出现，预测算一次越界。

`overuse.count/total` 的分母是所有不适用的「题目 × 动作」组合数。`controls.overused/total` 只统计整道对照题，一题误用多个动作也只算一次。两项不能相加。不合成总分，不强判胜负。四道题只能说明这几份回答发生了什么。要检验学生学习收益，还要看独立作答和后续迁移。

## 存放和限制

实验与课程目录同级，常规布局为 `local/style-tests/<run_id>/`。`private/design.json` 保存设计、题单、摘要和分派映射。`private/records.json` 保存带校验值的回答、排序和报告。课程备份和学生 ZIP 都不含实验目录。不要把中转答卷或报告复制到课程输入文件夹。

程序在单机锁内原子替换记录，以摘要发现意外改动。拥有完整目录的人仍能查看映射或重写记录。会话标识只能发现明显复用，不能认证身份。随机顺序可减弱位置偏差，评审员仍可能从措辞认出讲法。只把指定文件交给相应参与者。讲法正文中的自述、引文或题目也可能暴露身份，分发前应人工核对并取得相应授权。
