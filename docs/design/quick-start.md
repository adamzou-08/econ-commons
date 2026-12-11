# 快速开始

新课程第一张卡片只有两个选项。选「快速开始」后，先识别课程，已给过的信息直接用。学生只需把大纲拖进对话，也可以一起放课件和习题。AI 仍然先核对资料，再为每一包问讲解语言和本次学习范围。选择「完整设置」则走原有流程。已有课程不再弹出路径选择题。

## 调用

- 新建课程时用 `init COURSE --course TITLE --author-session ID --quick`，或用 `--from-pack ID` 替代 `--course TITLE`。设置与新课程一次写入。
- 已有课程想先上课时用 `setup COURSE --quick`。不要与节奏、日期或单项设置混用。反复执行不会改动已有选择。未设置节奏时默认按专题。没有选择的讲法、工具、补充资源和学习记录暂缓，原来已确认的讲法（含现成方案）仍然有效，未确认的草稿不生效。新课明确关闭记录开关，不建学习档案，不安装软件。
- `next --brief --lang zh` 或 `--lang en` 仍给出 `current`、`commands`、`card`。快速设置过的课程在 `course.json` 和 `next` 的完整或精简 JSON 多一个可选布尔值 `quick_start: true`。常规课程可以没有该字段。沿用 `schema: 1`。默认值不代替课纲、语言、范围确认、审查或导出。
- 第 01 包进入 `pack_teach` 时，卡片提示可以随时调整设置。`next` 是只读操作，同一状态重复查看仍能看到提示，后续包不会再显示。恢复记录用 `settings COURSE set learner on`，或 `setup COURSE --done learner`。其他项目依原有单项设置调整。

## 卡片

初次选路线用 `quick.welcome`、`quick.explain` 和 `card.options_course`。快速路线放资料时用 `quick.syllabus`、`quick.optional`。首次出包后的提示为 `quick.later`。保留原始步骤 ID 和步骤编号，快速卡片不要求学生逐项配置。每张卡片都由程序生成。
