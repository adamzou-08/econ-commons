---
name: max-pedagogy
description: 设置向导第 5 步「蒸馏教学风格」，或者学习者说「整理我的讲法」「帮我总结我喜欢的教法」时使用。从视频字幕、和 AI 的聊天记录、笔记里提炼出七段式教学规范 pedagogy/TEACHING_SKILL.md，由学习者一段一段确认。
---

# 蒸馏教学风格

遵守 `max-start` 的全程规则：讲人话，术语保留 English，一次只问一件事，命令由你运行。

先用一句话说清楚在做什么：「把你喜欢的讲法提炼成一份教学规范，以后每个课程包都照它写。」

## 1 起点

运行 `python3 -m tutormax pedagogy local/<课程> --status`。

- 现成方案：已经有维护者的 `TEACHING_SKILL.md`。问他是直接用，还是在它的基础上改。直接用就结束这一步。
- 自建课程：运行 `python3 -m tutormax pedagogy local/<课程> --template`，建好七段骨架和放材料的文件夹 `inputs/pedagogy/`。

## 先估算，再让他选怎么做

材料放进 `inputs/pedagogy/` 以后，运行 `python3 -m tutormax pedagogy local/<课程> --plan`，用白话告诉他：大约要多少用量、几次对话。然后让他选：

1. **现在在这里做**：一次只处理一份材料，见第 3 节。撞上额度就停，下次说「继续蒸馏」，从下一份接着做。
2. **拿到网页聊天里做（更省）**：运行 `python3 -m tutormax pedagogy local/<课程> --portable`，把生成的提示词文件路径告诉他；他把提示词和材料一起贴进 ChatGPT 或 Claude 的网页聊天，把得到的文件存下来交给你；你运行 `python3 -m tutormax pedagogy local/<课程> import <文件>`，校验通过后一段一段给他看，他说可以再 `--confirm`。
3. **先跳过**：`python3 -m tutormax setup local/<课程> --skip style`。出包照常，先用默认讲法（现成方案用维护者的版本），以后随时回来做。

## 2 取材（一次问一样，带他一步步做）

1. **视频**：他喜欢的老师或频道的视频链接。
   - 先试平台自带的字幕或文字稿（YouTube 在视频下方「…」→「显示文字稿」，B 站在播放器的字幕按钮）。能复制就请他复制下来，存成文本放进 `inputs/pedagogy/`。
   - 也可以由你在终端里取字幕：本机有 `yt-dlp` 时，运行 `yt-dlp --skip-download --write-auto-subs --sub-langs "zh.*,en.*" -o "local/<课程>/inputs/pedagogy/%(title)s" <链接>`。没装就先问他要不要装；不装就用上一种办法。
   - 只用他有权观看的公开视频，只取字幕，不下载视频本身。
2. **和 AI 的聊天记录**：他觉得讲得好的那几段对话。
   - ChatGPT：设置 → 数据控制 → 导出数据，邮件里会收到一个 ZIP，里面的 `conversations.json` 有全部对话。也可以直接打开那段对话，复制粘贴给你。
   - Claude：设置 → 隐私 → 导出数据；或者同样直接复制那段对话。
   - 请他只挑讲得好的几段，不要整份历史；存进 `inputs/pedagogy/`。
3. **笔记**：自己的笔记、错题本、老师的讲义里他喜欢的讲法。放进 `inputs/pedagogy/`。
4. 再问一两句：「你喜欢先看例子还是先看公式？」「讲到哪里你最容易走神？」

只用你真正读过、看过的内容。打不开的链接直接说。

## 3 提炼成七段

在这里做时，一份一份来：读完一份材料，把这份的要点写进 `local/<课程>/pedagogy/drafts/notes/<编号>.md`，运行 `python3 -m tutormax pedagogy local/<课程> --done-source <编号>`，再做下一份。全部做完，再合成七段。

按 `TEACHING_SKILL.md` 的七段写，每段写短句，每段写什么照模板里的注释：1 目的、2 触发、3 教学理念、4 讲解步骤、5 板书与图、6 说话方式、7 产出约定。

- 从材料借来的每条讲法写五项：动作、适用条件、一个原创示范、提问或变式、出处（文件名或链接；视频写大概时间）。
- 例子自己编，不照抄材料原文。
- 材料里没有的段落：问他一句；他也说不上来，就写 Max 的默认做法，并标明「默认」。
- 文末「出处」一节，每份材料或链接写一行。

## 4 确认

1. 一次给他看一段，问「这样讲合适吗？」，按他的话改。
2. 七段都看过、他说可以以后，运行 `python3 -m tutormax pedagogy local/<课程> --confirm`。
3. 以后改了这份文件，`--status` 会显示 `changed`：把改动给他看，再确认一次。
4. 以后想改讲法：运行 `python3 -m tutormax pedagogy local/<课程> edit`，按他的话改它打印出来的草稿，给他看改动，他说可以再 `--confirm`。旧版本都会保留。
5. 新讲法确认以后，已经建好的包继续用建包时冻结的那一版，审查结果不受影响；之后新建的包用新讲法。最新一包还没导出时，`next` 会问他要不要换成新讲法（`--json` 里是 `style_update`）。他说换，你再运行它给的 `refresh-style` 命令，然后按 `max-review` 重新审查；他不换，就照原版继续。这件事由他决定，不要替他运行。
