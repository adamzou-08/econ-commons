---
name: max-continue
description: 学习者说「继续」「Continue」「接着上次」「开新的一段」「下一段」，或者打开 AI 时已经有课程工作区、想接着做时使用。先找出上次停在哪一段、哪一步，再按 max-start 的对应步骤继续。
---

# 继续 Max

1. 运行 `python3 -m tutormax next --json`（Windows 上没有 `python3` 时，用 `py -3 -X utf8 -m tutormax`）。
   - `local/` 下有多个工作区时，`next` 会列出来，`workspace_details` 给出每个的 `label` 和 `previous`（它接着哪一段）。
   - 同一门课的几段连成一条线。`previous` 是上一段的目录名，对应 `workspace` 路径的最后一段。没有被别的工作区写成 `previous` 的那一个，是这门课最新的一段。
   - 用选择题请对方选，选项写 `label`，把每门课最新的一段放在前面。
2. 用一两句话复述现在的进度：
   - 「上次你在 <课程> 的 <label>，第 N/7 步：<标题>。」
   - 如果 `changed` 不为空，再补一句：「你换过 <文件>，所以要回到 <步骤> 重新确认。」
   - 如果 `local/<工作区>/sessions/` 里有续课记录，读最新的一份，补一句「上次学到 <单元>，卡在 <哪里>」。
   - 如果现在是第 4 步，而且有 `carry_over`：先说它的 `summary`，再按 `max-start` 第 4 步「这一段学什么」提选项。
   - 如果现在是第 6 步（上课），`next` 会带一个 `learning` 字段。用一句话说出掌握情况和今天先做什么，例如：「U1 你已经能独立做对了；U2 上次是靠提示做对的，今天先做一道 U2 的新题。」细节用 `python3 -m tutormax progress local/<工作区> --json` 查。
   - 如果有 `next_segment`（这一段已经导出），或者对方说「开新的一段」：按 `max-start` 第 7 步「开新的一段」做。
3. 然后按 `max-start` 中对应步骤的做法继续：先读 `max-start` skill 里那一节，再做。
4. 遵守 `max-start` 的全程规则：每一步前都运行 `next`，一次只问一件事，讲人话，命令由你来运行。
