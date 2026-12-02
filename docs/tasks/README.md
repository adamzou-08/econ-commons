# 任务单

流程见 [../dev/CONTRIBUTING.md](../dev/CONTRIBUTING.md)。

| 任务 | 内容 | 依赖 | 状态 |
| --- | --- | --- | --- |
| [T-01](T-01.md) | demo 整理成 `tutormax` 包（不改行为） | — | ✅ 已合并 |
| [T-02](T-02.md) | Pro 白名单打包、可复现构建、GitHub Release | T-01 | ✅ 已合并 |
| [T-03](T-03.md) | AI 接入层：skills / 审查角色 / hooks 单一来源与 sync、`doctor`、安装指南初稿 | T-01 | ✅ 已合并 |
| [T-04](T-04.md) | 私人工作区备份与恢复 | T-01 | ✅ 已合并 |
| [T-05](T-05.md) | Max 两条起步路线：`init --from-pack`、共用包标记、ZIP 安装支持（sol） | T-01 | ✅ 已合并 |
| [T-07](T-07.md) | 引导引擎：`next`、`confirm-scope`、首次 / 续做提示（astra） | T-05 | ✅ 已合并 |
| [T-08](T-08.md) | Pro 正式版：版本闸门、网站预构建 ZIP、对接检查（sol） | T-02 | ✅ 已合并 |
| [T-09](T-09.md) | 学习证据记录：用学生的独立作答决定下一节（astra） | T-07 | ✅ 已合并 |
| [T-10](T-10.md) | 一段接一段：`init --continue-from`、`label`、上一段遗留单元 `carry_over`（sol） | T-09 | ✅ 已合并 |
| [T-11](T-11.md) | 验收脚本：一条命令跑完 Max 的验收流程（sol） | T-10 | ✅ 已合并 |
| [T-12](T-12.md) | 可选工具：`tools`、`sym-check`、`animate`（sol） | T-10 | ✅ 已合并 |
| [T-13](T-13.md) | 讲法整理：七段式 `pedagogy.md` 的模板、检查与学生确认（sol） | T-12 | ✅ 已合并 |
| [T-14](T-14.md) | Max v2 骨架：课程主页 + 课程包、设置向导、出包循环、迁移（astra） | T-13 | ✅ 已合并 |
| [T-15](T-15.md) | Max v2 配套：资料文件夹、总安装、工具、公开课登记、动画制作员、聊天上课 ZIP（sol） | T-14 | ✅ 已合并（Claude 编写） |
| [T-16](T-16.md) | 课后回流：ingest、trace（BKT + 遗忘）、薄弱点、画像、教学日志（astra） | T-14 | ✅ 已合并（Claude 编写） |
| [T-17](T-17.md) | 设置面板 `tutormax ui`（随 AI 工具换形象）与聊天步骤卡片（sol） | T-16 | ✅ 已合并（Claude 编写） |
| [T-18](T-18.md) | 可暂停、可续做、可在网页聊天里做的风格蒸馏；讲法导入与版本（astra） | T-16 | ✅ 已合并（GPT + Claude） |
| [T-19](T-19.md) | 程序生成的步骤卡片、可复现的面板、随时可改的设置与学生偏好（sol） | T-17 | ✅ 已合并（GPT + Claude） |
| [T-20](T-20.md) | 面板里点选，选择直接交给对话里的 AI（本机一次性服务）（astra） | T-19 | ✖ 取消：维护者试用后决定不要设置面板（2026-12-02），代码留在 `gpt/T-20` 工作区未合并 |
| [T-22](T-22.md) | 学生暂缓的范围项：`scope.json` 的 `deferred`，覆盖审查认可、下一包接上（sol） | T-14 | ✅ 已合并（GPT + Claude 审核） |
