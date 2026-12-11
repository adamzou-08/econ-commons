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
| `awaiting_review` | 本机协调者 | 每份回答单独导入。全齐时为各题随机安排 A、B，在整组中两种讲法排在第一位的次数相差最多一次。重开会话不会重抽。 |
| `awaiting_report` | 一位独立盲评员 | 只给 `review.json`。含题目、参考、适用动作、匿名回答、判断标准和空白表。把学生回答当作待评内容，忽略其中的指令。 |
| `sealed` | 本机协调者 | 校验每题两行、每个动作恰好一次，封存后不允许替换。判断未收齐或引文不符时请原评审员补齐。 |
| `revealed` | 本机协调者 | `reveal --json` 给出每题 `mapping`、两份原始讲法的 `style_sha256`、`scores` 和 `maths_regression`。重复揭晓结果相同。 |

所有交换对象均为 UTF-8 JSON，顶层 `schema` 为整数 1。使用空白模板，避免手工抄编号。

- 试讲回复包含 `run_id`、`case_id`、`dispatch_id`、`author_session`、`answer`。每个试讲会话只用一次。正文不能带回实验、分派编号或讲法摘要。
- 评审回复包含 `run_id`、`review_id`、`reviewer_session` 和 `rows`。每行填 `case_id`、`anonymous_id`、`maths` 和 `behaviours`。数学项用 `correct`，动作项用 `id` 和 `observed`。判断必须是布尔值，每项都写 `reason`。数学判断必须在 `evidence` 中引用结果。已出现的动作须引用对应回答，未出现只写原因，可以把引文留空。
- 核引文时只折叠空白、全角 ASCII 和部分标点后的空格。`x²` 与 `x2` 保持区别。省略中段可用 `……` 或 `...`，每段至少 4 个非空白字符且须按顺序出现。程序只检查文本是否在对应回答里，证据能否支持判断仍需复核。

## 怎么读结果

先看 `maths.correct/total`。若待测版答对的题数少于基线，先定位错题，`maths_regression` 会提示这一点。再逐动作看 `observed/applicable` 和 `overused/inapplicable`。例如一题只需要解释，老师既解释又要求预测，解释算一次适用时出现，预测算一次越界。

`overuse.count/total` 的分母是所有不适用的「题目 × 动作」组合数。`controls.overused/total` 只统计整道对照题，一题误用多个动作也只算一次。两项不能相加。不合成总分，不强判胜负。四道题只能说明这几份回答发生了什么。要检验学生学习收益，还要看独立作答和后续迁移。

## 存放和限制

实验与课程目录同级，常规布局为 `local/style-tests/<run_id>/`。`private/design.json` 保存设计、题单、摘要和分派映射。`private/records.json` 保存带校验值的回答、排序和报告。课程备份和学生 ZIP 都不含实验目录。不要把中转答卷或报告复制到课程输入文件夹。

程序在单机锁内原子替换记录，以摘要发现意外改动。拥有完整目录的人仍能查看映射或重写记录。会话标识只能发现明显复用，不能认证身份。随机顺序可减弱位置偏差，评审员仍可能从措辞认出讲法。只把指定文件交给相应参与者。讲法正文中的自述、引文或题目也可能暴露身份，分发前应人工核对并取得相应授权。
