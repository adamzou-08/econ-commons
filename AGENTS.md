# 用 Codex 开始 Max

Max 是 ECON Commons 的本地课程助手。它帮你确定学习范围、写教案和练习，并在两次独立审查通过后打包教案。课程工作区放在仓库的 `local/` 下。

在仓库根目录运行 `python3 -m tutormax doctor`。Windows 如果使用 `py`，运行 `py -3 -X utf8 -m tutormax doctor`。按标有 ✗ 的提示处理，再开始建课。

- 学习者说「用 Max 为我的课建工作区」或要用 Max 开始一门课时，调用 `max-new-course`，项目 skill 位于 `.agents/skills/max-new-course/SKILL.md`。
- 教案准备好，或学习者要求审查、核对、导出时，调用 `max-review`，项目 skill 位于 `.agents/skills/max-review/SKILL.md`。分别派发 `.codex/agents/` 中的 `coverage-check` 和 `math-check` 只读角色。

项目 skills 未加载时，读 `tutormax/skills/` 下对应的 `SKILL.md`。项目角色未加载时，在仓库根目录为各角色分别取得独立审查命令，把 `local/my-course` 换成当前的工作区路径。

```sh
python3 -m tutormax request local/my-course coverage-check --codex-command
python3 -m tutormax request local/my-course math-check --codex-command
```

在 macOS Terminal 或 Windows Git Bash 分别运行输出的 `codex exec -s read-only` 管道，每条命令都会创建独立审查进程。把真实返回的 JSON 保存到各自的报告文件。Windows 如果使用 `py`，获取命令时用 `py -3 -X utf8 -m tutormax` 开头。

项目 hooks 未加载时，启动后运行 `doctor`，提交或推送前从仓库根目录运行 `python3 scripts/privacy_check.py`（Windows 用 `py -3 -X utf8 scripts/privacy_check.py`）。`tutormax check` 和 `tutormax pack` 会拦截缺项、错项和待审内容。
