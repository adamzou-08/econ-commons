---
name: max-review
description: 教案写好后需要独立审查，或学习者要求「审查」「核对」「检查」「导出」，或 `tutormax next` 的子步是 request_reviews 或 fix_findings 时使用。负责派三位只读审查员、保存他们的报告，再运行 check。
---

# 三位审查员：范围、数学、模拟学生

**为什么要独立审查**：写教案的人容易放过自己的漏洞。三位审查员在各自独立的上下文里只读材料：
- `coverage-check` 先把所引原文讲到的每种情形列出来，再对照目标和教案，并给每个公式、结论钉住出处；
- `math-check` 先自己把题做一遍，再对照答案；
- `step-check` 扮演只拿到教案的学生，逐行重做推导，标出跟不上的地方。

工作区路径记作 `local/<ws>`。

## 步骤

1. **取请求**。下面三条命令各输出一个 JSON，里面有空白的报告模板和当前内容的指纹（`snapshot`）。改过教案后再取，请求里会有 `changed_units`：审查员只需重查这些单元。
   ```sh
   python3 -m tutormax request local/<ws> coverage-check
   python3 -m tutormax request local/<ws> math-check
   python3 -m tutormax request local/<ws> step-check
   ```
2. **分派**。
   - **Claude Code**：用 Agent 工具并行派出三个项目角色，`coverage-check`、`math-check` 和 `step-check`，定义在 `.claude/agents/`（它们用便宜一档的模型，写教案的你不用换）。会话不是在 Max 文件夹里开的、这些角色没有加载时，为每个角色派一个通用子代理，把 `tutormax/agents/<角色>.md` 的全文作为它的说明。每个角色只给三样东西：它自己的请求、工作区路径、一个本次分派标识（例如 `cov-<时间>`、`math-<时间>`、`step-<时间>`）。
   - **Codex**：项目角色已加载时，按角色分别派发。没有加载时，运行 `python3 -m tutormax request local/<ws> <角色> --codex-command`，再运行它输出的那条 `codex exec -s read-only` 命令。每个角色单独开一个进程。
3. **保存**。
   - 把每位审查员**真实返回**的 report JSON 原样存到 `local/<ws>/reviews/<角色>.json`（`coverage-check.json`、`math-check.json`、`step-check.json`）。不要自己补写，也不要改动结论。
   - 把「分派标识 ↔ 客户端显示的 agent ID」的对应关系记在 `local/<ws>/reviews/dispatch.log`。
4. **检查**。运行 `python3 -m tutormax check local/<ws>`。
   - 显示 `PASS`：告诉学习者已经通过，可以开始上课，并把 `check` 打印的「这次 PASS 查过 / 没查」那一句用人话告诉他，不要说得比它多。
   - 显示 `BLOCKED`，或报告里有错项、`unresolved`：
     1. 把每个问题用一句人话列给学习者看。
     2. 修改教案。
     3. **重新取请求，再审一遍**。内容改过后，旧报告会自动作废，`check` 会拦下来。
5. **导出**。学习者要导出时，运行 `python3 -m tutormax pack local/<ws>`。

**只有 `pack` 导出的 ZIP 能交给学习者。** `check` 没显示 `PASS` 时，不能说「通过」或「审过了」，也不能自己拼 ZIP、改名或只挑几份文件打包给他。`check` 提示 exports/ 里有不是 pack 导出的文件时，告诉他那份没经过审查。

## 规则

- 审查员只读文件，不改文件。改文件和保存报告只由你（主会话）来做。
- 你给教案打的分，以及其他审查员的结论，都不要告诉审查员。
- 缺上下文或额度不够时：
  - 报告留在 pending 状态；
  - 告诉学习者现在停在哪一步；
  - 告诉他以后说「继续」就能接着审查。
