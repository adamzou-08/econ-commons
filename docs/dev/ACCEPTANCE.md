## 收到「验收 Pro 和 Max 迁移 demo」时

1. 从仓库根目录运行 `python3 scripts/verify.py`。打开 build/release.json。验证两课各有中、英下载，各解压一份，查看 01 指令、03 备课、04 覆盖和 05 正确性复查。ECON0005 应能说明 syllabus × slides，ECON0010 应能说明 Frank × AMET。两门课都应说明缺件时怎样开课。
2. 运行 `python3 -m tutormax demo local/probability` 创建原创示例。已有这份工作区时继续使用；要盲测时用新的 local/ 子目录。先运行 `python3 -m tutormax check local/probability`，应看到具体缺哪两份报告。
3. 分别运行以下两条命令取得当前版本的请求。用 Agent 工具按角色名分派两个独立上下文。给每个角色对应的请求、相对于本项目的工作区路径和本次分派标识。让它阅读自己的角色说明与指定材料。作者的评分和另一位审查者的结论留在主会话。每次保存报告时保留真实分派记录，可把客户端显示的 agent ID 与分派标识的对应关系记在 local/ 下。

~~~sh
python3 -m tutormax request local/probability coverage-check
python3 -m tutormax request local/probability math-check
~~~

4. 把各角色真实返回的 report JSON 原样写进 local/probability/reviews/coverage-check.json 和 math-check.json。请求中的 report 是带空栏的模板。缺上下文、额度不足或有疑问时留在待审，并向使用者说明哪一步可续。修订材料后必须为新指纹重新取请求。
5. 运行 `python3 -m tutormax check local/probability`，随后运行 `python3 -m tutormax pack local/probability`。解开 ZIP 检查 TEACHER.md、PRACTICE.md、ANSWERS.md、COVERAGE.md、manifest.json。核验清单应该逐文件对得上。可在另一份新工作区做两个盲测，分别删去 U2 对「条件概率无定义」的解释和把 Q1 的答案改成 3/4。审查者各自先做题或先列原件目标，之后才对教案。记录实际抓到的问题并把结论反馈给维护者。
6. 要核对网站对接，阅读 [docs/migration.md](../migration.md)。有现成网站工程时用 `python3 scripts/verify.py` 的 `--hub` 参数只读对照。审计反馈按「可以接入」「需要改动」「需要产品决策」写清文件和复现步骤。
