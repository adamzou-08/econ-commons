# 用 Claude Code 开始 Max

Max 是 ECON Commons 的本地课程助手。它帮你确定学习范围、写教案和练习，并在两次独立审查通过后打包教案。课程工作区放在仓库的 `local/` 下。

在仓库根目录运行 `python3 -m tutormax doctor`。Windows 如果使用 `py`，运行 `py -3 -X utf8 -m tutormax doctor`。按标有 ✗ 的提示处理，再开始建课。

- 学习者说「用 Max 为我的课建工作区」或要用 Max 开始一门课时，调用 `max-new-course`。
- 教案准备好，或学习者要求审查、核对、导出时，调用 `max-review`。用 `coverage-check` 和 `math-check` 两个只读角色分别审查，把它们真实返回的报告保存到课程工作区。

`tutormax check` 和 `tutormax pack` 会拦截缺项、错项和待审内容。
