# 这次用到了哪些资料

## 备课时

`next --brief` 在已建包的正常流程里附带 `materials`。`ids` 按用途列出每类前八个编号，`counts` 给总数，`action` 提醒怎样用，`command` 只读查看当前包的完整明细。`next --json` 的 `action` 为中英双语。原来的 `commands` 保持不变。先核实文件内容，文件名只做提示。

1. 用课纲的具体小节界定目标。找出课件用了哪些记号、讲过哪些情形。
2. 若习题相关，把原题号和对应页放进同一目标的 `refs`，例如 `{"source":"R1","at":"p. 2 Q4"}`。保留主要来源的引用。说清学生要做的动作，按同一种技能写新题，给学生自己动手。习题难度和考纲范围都需另外核实。
3. 把对应原文放到本机 `SOURCES.md` 的 `## T1 · R1 p. 2 Q4` 下。条目必须有正文才显示有摘录。暂缓项放在 `scope.deferred` 并写明原因。没有选、选了没引用、已暂缓分别说明。
4. 用 `materials COURSE usage --pack 01 --lang zh` 查看。面向学生只挑一条有用的对应关系和需要决定的缺口，不贴本机目录、整张表或原文。比如「课纲 §1 里限制样本空间这个方法，在 U1 演示。习题第 2 页第 4 题也要用，学完用 Q1 自己试试。」只在有这些证据时这样说。

## 结果

`materials COURSE usage [--pack NN] [--json] [--lang zh|en]` 默认最新包，不扫描登记，不更新任何状态，不进导出包。`sources` 中是课程相对路径、编号、用途、是否入选、文件问题和位置列表 `links`。`role=practice` 是根据参考资料文件名识别的候选，登记仍是 `reference`。课纲 `syllabus`、课件 `slides`、参考资料 `reference`、个人笔记 `personal-note` 沿用原分类。存疑时按文件内容核实。

- `scope` 取 `draft`、`incomplete`、`stale` 或 `confirmed`。只有三审对当前快照全部有效，`reviewed` 才为真。任何一份过期或未通过，只显示范围和摘录证据。
- `goals` 为目标及暂缓项编号到名称的映射。位置字段 `at` 原样沿用引用，`excerpt` 只表示找到了同编号、同位置的非空摘录。`declared` 是计划，`reviewed` 给出这一目标的 `units` 与 `questions`，有具体论断或清点记录时另列 `claim_units`、`requirements`。`read_range` 是主来源的审查范围。一条引用和一道练习共享目标，不代表原题被照搬。
- `deferred` 保留原因，并按 `inventory.covered_by` 对齐审查清单。`deferred_without_refs` 是未列位置的暂缓编号。`unassigned` 是找不到对应目标或位置的摘录，`outside_selection` 是引用了本包未选的资料。无位置时分别显示 `uncited`（已选但没找到关联）和 `not_selected`（不在本包）。
- 只反映已记下的位置。未列出的页没有可靠的逐页清单，也不能仅凭登记、摘录或审查记录保证教学效果。
