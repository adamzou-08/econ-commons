# 路线图

起点：GPT 的迁移 demo（Pro 资源包生成器 + Max 原创示例课 + 两个审查角色，12 项测试通过）。

## 目标结构

```
tutormax/           Max 命令行（python3 -m tutormax ...），只用标准库
  agents/           审查角色的唯一源文件
  skills/           skills 的唯一源文件（SKILL.md）
  hooks.json        抽象 hook 表；`tutormax sync` 生成 .claude/ 与 Codex 端的配置
pro/                Pro 资源包源文件 + kit.json 打包白名单
scripts/            维护者工具：build_pro.py、privacy_check.py、verify.py
examples/           原创示例课（不含任何课程原件）
docs/               安装指南（macOS / Windows）、备份、发布、任务单
tests/              单元测试与门禁测试
.github/workflows/  CI（macOS / Windows / Linux）与 Pro 发布
```

学生的课程工作区放在 `local/`（Git 忽略），备份用 `tutormax backup`，或推到学生自己的**私有**仓库。

## Pro 与 Max 的定位（2026-11-23 维护者确认）

- **Pro**：Max 教学内容的简易版。教学风格提炼（pedagogy condensation）已经做好；不用 sub-agent，由 Project 里的 AI 自己复查（备课、范围自查、正确性自查）；不含动画和专业软件。相当于维护者本机 workflow 的简易版。
- **Max**：满血版。两条起步路线：① 用维护者的课程范围和教法（`init --from-pack`）；② 自建课程、自己提炼（0.1 先手写一两条讲法，自动提炼在 0.2）。由 AI 引导配置 sub-agent 和专业软件。
- Pro 带走的是**现成教法和复查指引**；Max 多出来的是**自建课程、独立审查和按需工具**。两者读取同一份包（`pro/`）。
- Max 的入口是对 AI 说「开始 Max」或「继续」，引导由 `tutormax next` 每次重新推算。

## AI 接入分层（2026-11-23 维护者认可）

Claude Code 和 Codex 都支持 skills（`SKILL.md`）、子代理和 hooks。Max 用同一套源文件，由 `tutormax sync` 生成两边的配置。

| 层 | 放什么 | 原则 |
| --- | --- | --- |
| `tutormax` 命令行 | 拦截缺项 / 错项 / 待审、打包、备份、doctor | 硬规则只写在这里，与用哪个 AI 无关 |
| Skills | 每个阶段怎么做：建课程与范围、教学风格提炼、备课、审查、导出 | 流程知识；Pro 的教学方法本身也是一个 skill，Max 能为自己的课提炼出新的 skill |
| 审查角色（子代理） | coverage-check、math-check，之后 style-test | 独立上下文，只读 |
| Hooks | 开工时跑 doctor 给 AI 当上下文；提交 / 推送前跑隐私检查 | 只做护栏；逻辑在 `tutormax hook …`，工具配置只是薄接线 |
| 插件（以后） | 把 skills、角色、hooks 打包成 Claude Code / Codex 插件，从本仓库的插件市场一条命令安装 | Max 0.1 先用项目级配置（clone 后在仓库里打开即加载） |

## 开源项目对照后的取舍（2026-11-24 维护者决定）

对照了 8 个开源 AI Tutor 项目的源码（报告在维护者本机 `max-research/ARCHITECTURE_COMPARISON.md`）。

| 做法 | 来源 | 决定 | 落点 |
| --- | --- | --- | --- |
| 先试一节样课再备整周 | anything-to-course | 不采纳 | — |
| 对照外部课纲补范围缺口（只作建议，学生确认后才加） | Tutor Builder（借思路） | 采纳 | `max-start` 第 4 步，已写入 |
| 七段教学规范 × 维护者风格库 | EduNUWA（MIT）× STYLE_KIT | 采纳，已完成 | [design/teaching-skill.md](design/teaching-skill.md)；Pro 0.9.1 的 `TEACHING_SKILL.md` |
| 用学生的独立作答决定下一节 | learning-tutor（只借思路）、BloomTutor（MIT） | 采纳，已完成 | [T-09](tasks/T-09.md)：`record`、`progress`，第 6 步 `next` 带 `learning` |
| 数学审查员先盲解边界变式 | Tutor Builder | 不采纳 | — |

同时修复：`check` 和 `pack` 在资料或目标改动后，要求重新确认范围，与 `next` 一致。

不做：数字人或音色克隆、通用 agent 平台和账号系统、首次就生成整门多媒体课程、把 Manim 或语音转写设为安装前提。

## Max 用于任何课程（2026-11-24 维护者决定）

- Lite 和 Pro 只服务 ECON0010 / ECON0005，可以继续按周组织。
- Max 要能用于任何课程，包括不按周上的课（例如 A-level）。不加「课程地图」：太重，AI 上下文有限，也不是每门课都整理得出来。
- **Max v1 一个工作区 = 一段**：可以是一周、一章、一个考点或一套真题。v2 的课程主页与课程包见 [Max v2](design/max-v2.md)。
  - 第 4 步先做「这一段学什么」：AI 只读 syllabus / spec（或学生一句话的目标）和上一段的 `carry_over`，提 2–3 个选项（学什么、多长时间、为什么），由学生选、改或自己写，然后写进 `label` 和目标。
  - 开新的一段：`init --continue-from` 带过去课程名、语言、讲法和 syllabus / reference / personal-note，不带 slides；`next` 在第 4 步给出上一段没掌握的单元（`carry_over`），导出后给出开下一段的命令（`next_segment`）。
- 代码和 skill 不写死课程名：现成方案的选项来自 `pro/catalogue.json`（`next --json` 的 `packs`），`tests/test_course_neutral.py` 拦截 ECON、UCL、Moodle、「本周」这类字样。
- 落点：[T-10](tasks/T-10.md)；`max-start` 第 2、3、4、7 步和 `max-continue` 已改写。
- [T-22](tasks/T-22.md) 已完成：`scope.json` 可以记录暂缓项，范围审查会核对，下一包定范围时可再选。

## 里程碑

| # | 里程碑 | 内容 | 任务 |
| --- | --- | --- | --- |
| 0 | 搭仓库 | 导入 demo、MIT、.gitignore、隐私检查、CI | ✅ |
| 1 | Max 0.1 骨架 ✅ | `tutormax` 包；skills / 审查角色 / hooks 单一来源并同步到 Claude Code 与 Codex；`doctor`；备份与恢复；安装指南初稿（待联网核对 `TODO(verify)`） | T-01、T-03、T-04 ✅ |
| 2 | Pro 1.0 | `kit.json` 白名单（T-02 ✅） + manifest/SHA-256 + 可复现构建 + tag 触发 Release；完整公式表与章节笔记（Claude 导入）；`TEACHING_SKILL.md`、示范对话、风格测试 ✅（2026-11-24）；维护者用自己一周的课件在 ChatGPT 和 Claude 各试一节（待做）；网站 Pro 下载改指向 Release | T-02 + Claude |
| 3 | Max 0.1 验收 | 两个审查角色在 Claude Code 与 Codex 真实分派；缺项、错项、待审一律拦截；示例课从安装跑到导出 Lite ZIP；不会编程的同学在 Mac、Windows 各装一次 | Claude + 同学 |
| 4 | Max 0.2 | 讲法整理：`pedagogy --template/--status/--confirm` 与 skill `max-pedagogy`，七段格式同 TEACHING_SKILL（T-13 ✅）；可选工具：`tools`、`sym-check`（SymPy）、`animate`（Manim）（T-12 ✅）；验收脚本 `scripts/acceptance.py`（T-11 ✅）；快速开始、第三位审查员、讲法随包冻结、资料用到哪、教具图（T-22–T-27c ✅）。仍待做：讲法盲评工具已就绪（T-24、T-25），还没用真实模型跑过；SymPy / Manim 安装说明在 Mac、Windows 实装核对；`uv.lock` | ✅ 0.2.0 已发布（2026-12-12），待做项留到下一版 |
| 5 | 公开 | 发布前审计；仓库改为 Public；skills / 角色 / hooks 打包成插件并上架本仓库的插件市场；网站 Max 页换成真实安装指引（✅ 2026-12-02：让自己的 AI 下载仓库，再说「开始 Max」） | 仓库公开：维护者操作 |

## 内容闸门

见 [dev/CONTRIBUTING.md](dev/CONTRIBUTING.md#内容闸门)。
