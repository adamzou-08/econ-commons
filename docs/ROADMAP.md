# 路线图

起点：GPT 的迁移 demo（Pro 资源包生成器 + Max 原创示例课 + 两个审查角色，12 项测试通过）。

## 目标结构

```
tutormax/           Max 命令行（python3 -m tutormax ...），只用标准库
  agents/           审查角色的唯一源文件，同步到 .claude/agents/ 和 Codex 端
pro/                Pro 资源包源文件 + kit.json 打包白名单
scripts/            维护者工具：build_pro.py、privacy_check.py、verify.py
examples/           原创示例课（不含任何课程原件）
docs/               安装指南（macOS / Windows）、备份、发布、任务单
tests/              单元测试与门禁测试
.github/workflows/  CI（macOS / Windows / Linux）与 Pro 发布
```

学生的课程工作区放在 `local/`（Git 忽略），备份用 `tutormax backup`，或推到学生自己的**私有**仓库。

## 里程碑

| # | 里程碑 | 内容 | 任务 |
| --- | --- | --- | --- |
| 0 | 搭仓库 | 导入 demo、MIT、.gitignore、隐私检查、CI | ✅ |
| 1 | Max 0.1 骨架 | `tutormax` 包；`doctor`；审查角色单一来源并同步到 Claude Code 与 Codex；备份与恢复；安装指南初稿 | T-01 → T-03、T-04 |
| 2 | Pro 1.0 | `kit.json` 白名单 + manifest/SHA-256 + 可复现构建 + tag 触发 Release；完整公式表与章节笔记（Claude 导入）；`TEACHING_SKILL.md` 与示范对话（**等内容闸门**）；维护者用自己一周的课件在 ChatGPT 和 Claude 各试一节；网站 Pro 下载改指向 Release | T-02 + Claude |
| 3 | Max 0.1 验收 | 两个审查角色在 Claude Code 与 Codex 真实分派；缺项、错项、待审一律拦截；示例课从安装跑到导出 Lite ZIP；不会编程的同学在 Mac、Windows 各装一次 | Claude + 同学 |
| 4 | Max 0.2 | Pedagogy Condensation 模块（资料 → 逐段笔记 → 教学动作 → 教学协议 + 示范对话 → 模拟学生测试）；可选模块 math（SymPy）、animation（Manim）；届时引入 `uv.lock` | 待定 |
| 5 | 公开 | 发布前审计；仓库改为 Public；网站 Max 页换成真实安装指引 | 维护者决定 |

## 内容闸门

见 [dev/CONTRIBUTING.md](dev/CONTRIBUTING.md#内容闸门)。
