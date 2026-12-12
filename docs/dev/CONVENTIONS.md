# 约定：语言、术语、模板、模块分工、代码风格

Claude 和 GPT 都按这份约定写和读。新的任务单和报告必须照这里的模板；旧的可以不改。

## 1 语言

| 写什么 | 用什么语言 |
| --- | --- |
| 代码、标识符、注释、docstring、提交信息、测试名 | English |
| 学生会读到的文字（命令输出、错误提示、步骤卡片） | 只放在 `tutormax/locales/zh.json` 和 `en.json`，代码按键取用（`tutormax/i18n.py` 的 `tr` / `text` / `pair`） |
| 任务单、报告、设计文档 | 中文（维护者读）；代码里的名字、命令、字段用反引号，保持 English |
| skill（`tutormax/skills/*/SKILL.md`） | 中文；它们是写给 AI 的指令，AI 用学生的语言跟学生说话 |

- 两份语言文件的键必须一一对应，英文文件不能有中文；`tests/test_locales.py` 会检查。
- 新增文案：先定键名（`<模块>.<说明>`，例如 `settings.use_cadence`），再在两份文件里同时加。

## 2 术语表

代码、文档、skill 都用同一套名字。

| 中文 | English | 代码里的名字 | 一句话定义 |
| --- | --- | --- | --- |
| 课程主页 | course home | `home`，目录 `local/<course>/` | 一门课的根目录：设置、资料、讲法、学习档案、课程包都在里面 |
| 课程设置 | course settings | `course.json` | 课程主页里的设置文件，schema 1 |
| 现成方案 | ready-made plan | `route: "ready-made:<id>"` | 从 `pro/` 导入维护者的讲法和参考资料；清单在 `pro/catalogue.json` |
| 自建课程 | own course | `route: "own"` | 学生自己的课 |
| 资料 | materials / sources | `sources`、`inputs/syllabus|slides|references/` | 学生放的课纲、课件、参考资料；只在本机 |
| 设置向导 | setup wizard | `SETUP`（`guide.py`） | 第一次用时的 8 步 |
| 步骤 | step | `current.id`、`steps[]` | 向导或出包循环里的一步 |
| 必做 / 可以跳过 | required / optional step | `OPTIONAL`（`course.py`） | 向导第 1–4 步必做，第 5–8 步可以跳过；跳过记在 `setup` |
| 出包循环 | pack loop | `CYCLE`（`guide.py`） | `pack_new` → `pack_scope` → `pack_lesson` → `pack_export` → `pack_teach` |
| 课程包 | lesson pack, pack | `packs/<NN>/`、`pack_id` | 一次课的范围、教案、审查和导出；编号两位数 |
| 段 | segment | （v1，已由课程包取代） | v1 的一个工作区；只在迁移时出现 |
| 范围 | scope | `scope.json`、`targets` | 这一包学什么，以及每个目标在资料里的出处 |
| 双审 | dual review | `coverage-check`、`math-check` | 两个独立、只读的审查员；报告对上当前快照才能导出 |
| 快照 | snapshot | `snapshot`、`fingerprints` | 教案、范围、资料和讲法的指纹汇总；任何一项改了，审查就要重做 |
| 讲法 / 教学规范 | pedagogy, teaching style | `pedagogy/TEACHING_SKILL.md` | 七段格式的教学规范，每个包照它写 |
| 风格蒸馏 | (style) condensation | `pedagogy` 命令、`max-pedagogy` | 从视频字幕、聊天记录、笔记里提炼讲法 |
| 专业工具 | tools | `tools`（`course.json`） | Manim、Mathematica、SymPy 等，只是推荐；学生可以指定任何工具 |
| 公开课补充 | supplements | `supplements.json` | 学生同意登记的公开课链接 |
| 动画制作员 | animator | `tutormax/agents/animator.md` | 唯一可写的子 agent，只写包的 `animations/`、`media/` |
| 学习档案 | learner space / record | `learner/` | 作答事件、教学日志 |
| 作答 | attempt | `kind: "attempt"` | 学生对练习、变式或课中提问的一次回答；说「懂了」不算 |
| 标注 | labels | `max-labels/1` | 主 agent 读聊天记录后写的作答标签，`ingest` 当作不可信输入校验 |
| 课后报告 | after-class report | `max-report/1` | 上课的 AI 在聊天里输出的总结，只作参考 |
| 知识点 | knowledge component, KC | `kc = "<pack>/<unit>"` | 掌握程度计算的单位 |
| 掌握程度 | mastery | `p`、`p_now`（`trace.py`） | BKT 算出的概率；`p_now` 已计入遗忘 |
| 薄弱点 | weak point | `weak`、`review_first` | 掌握低于 0.6 或到了复习日期的知识点 |
| 学生偏好 | preferences | `preferences.md` | 没有对应设置的要求，例如「讲慢一点」 |
| 步骤卡片 | step card | `next --card` | 程序生成的聊天卡片，AI 原样贴出 |
| 主 agent | main agent | — | Claude Code 或 Codex 里带学生走流程的 AI |
| 上课 AI | teaching chat | — | ChatGPT 或 Claude 聊天里上课的 AI |

## 3 模板

### 任务单 `docs/tasks/T-xx.md`

```
# T-xx · 标题

> 约定见 docs/dev/CONVENTIONS.md

## 背景
## 目标
## 可改文件
## 接口（新增或改变的 CLI 和 JSON 形状）
## 规则
## 测试
## 验收
## 不做
## 模型与理由
```

### 报告 `docs/tasks/T-xx.report.md`

```
# T-xx · 标题 交付报告

## 改动
## 接口变化
## 测试与结果
## 未完成
## 待决定
```

## 4 模块分工

一个模块管一件事；跨模块只调用对方公开的函数，不读写对方的文件格式。

| 模块 | 负责 | 不做 |
| --- | --- | --- |
| `cli.py` | 解析参数、调用各模块、统一报错 | 业务逻辑 |
| `course.py` | `course.json`、资料登记、课程包编号与选择、设置校验 | 渲染、审查 |
| `workspace.py` | 一个包的范围、引用、快照输入 | 写课程设置 |
| `figures.py` | 课程包教具生成、读数复算、教具标记与已验证文件 | 改写教案、替审查员判断教学质量 |
| `guide.py` | 由文件推出当前步骤（`next`） | 写任何文件 |
| `card.py` | 步骤卡片文字 | 推导状态（只用 `guide` 的结果） |
| `i18n.py` + `locales/` | 学生会读到的文字 | 业务逻辑 |
| `review.py`、`progress.py` | 审查请求与校验、导出清单、门禁证据 | 改教案 |
| `pack.py`、`chatpack.py` | 导出 ZIP、开课指令与课后报告格式 | 带出 `inputs/`、`learner/` |
| `pedagogy.py` | 讲法模板、状态、确认（T-18 加：蒸馏进度、导入、版本） | 调用 AI、联网 |
| `style_test.py` | 独立的讲法对照实验、匿名评审、证据核对与揭晓 | 调用 AI、改变课程设置、代替课程包三审 |
| `materials.py` | 资料文件夹说明与扫描登记 | 读文件内容做教学判断 |
| `usage.py` | 按资料位置汇总范围、摘录、暂缓和有效审查中的讲解及练习 | 写回课程、推断未列出的考点 |
| `settings.py` | 设置的查看、修改、修改记录、学生偏好 | 改讲法内容 |
| `tools.py` | 可选工具的检测、记录、调用 | 自动安装 |
| `supplements.py` | 公开课链接登记 | 抓取网页 |
| `learner.py` | v1 包内作答记录（`record` / `progress`） | 课程级学习档案 |
| `ingest.py` | 校验标注、写作答事件、写教学日志 | 打标签 |
| `trace.py` | BKT、遗忘、薄弱点、画像（只读） | 写文件 |
| `migrate.py` | v1 工作区迁成课程主页 | 改教案或审查报告 |
| `packs.py` | 读 `pro/` 清单、准备现成方案导入 | 写课程设置 |
| `doctor.py` | 环境检查 | 修改环境 |
| `hooks.py`、`sync.py` | AI 工具的接线与生成文件 | 业务逻辑 |
| `backup.py`、`portable.py` | 备份恢复；安全读写、ZIP、JSON | 业务逻辑 |

**新增时的规则**

- **新模块**：先在上表加一行（负责 / 不做），再写代码；有测试文件 `tests/test_<模块>.py`。
- **新 CLI 子命令**：在 `cli.py` 注册，逻辑放进对应模块；`--json` 输出带 `schema` 字段；学生会读到的输出放进语言文件。
- **新语言键**：两份文件同时加；用计算出来的键名（前缀加变量）时，把前缀加进 `tests/test_locales.py` 的前缀列表。
- **新 JSON 格式或版本**：写进 `docs/design/` 对应文档；带 `schema` 或 `format` 字段；读旧版本要兼容，或者提供迁移。

## 5 审核时会查的代码风格

- 只用 Python 标准库；兼容 Python 3.9（macOS 自带的 `/usr/bin/python3`）。
- 输出确定：同样的输入，输出逐字节相同；不写时间戳和随机数，除非那就是要记的数据。
- 错误提示走语言文件，白话，说清楚错在哪、怎么改；不让 Python 报错栈出现在学生面前。
- 步骤卡片这类给学生看的文字由代码生成，AI 不手写。Max 全程在对话里进行，不打开本地网页（2026-12-02 起取消了设置面板）。
- 路径一律经过 `portable.local_path` / `local_file`，拒绝 symlink 和越界路径；外部输入当作不可信。
- 新功能和测试一起交；不删审查门禁相关的已有断言。
- 提交前：两个 Python 版本全部测试、`python3 scripts/privacy_check.py`、`python3 -m tutormax sync --check`、`python3 scripts/acceptance.py`。
