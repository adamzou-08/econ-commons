# ECON Commons · Pro / Max 迁移 Demo

在 Claude Code 里打开本目录，说「验收 Pro 和 Max 迁移 demo」。交接入口是 [CLAUDE.md](../CLAUDE.md)。本仓包含可独立运行的课程包生成器、一个 Max 课例和原站的对接函数。发布与架构取舍由项目维护者决定。

| 入口 | 可以看到的结果 |
| --- | --- |
| [Pro 生成器](../scripts/build_pro.py) | ECON0005 与 ECON0010 各有中、英两种下载。每包十份材料，包括可复制的项目指令、备课指令、两种复查、课程专用讲法、原创例子和公式。两版的启动说明和指令使用所选语言，其余学习文档提供中英对照。 |
| [Max 原创课例](../examples/probability) | 两个条件概率目标、两段教学、两道练习和单独的答案。Claude Code 可分派覆盖与正确性审查，复跑后导出学生包。 |
| [网站对接](../scripts/site_bridge.py) | 沿用 study-hub 的课程编号、翻译字段、阅读器和下载目录。接入点与可供 GitHub 使用的材料见 [迁移说明](../MIGRATION.md)。 |

## 本地试跑

需要 Python 3.9 或以上。以下命令在仓库根目录执行。Windows 可用 `py -3` 代替 `python3`。

~~~sh
python3 scripts/verify.py
python3 -m tutormax demo local/probability
python3 -m tutormax request local/probability coverage-check
python3 -m tutormax request local/probability math-check
python3 -m tutormax check local/probability
~~~

第一条命令生成四个 ZIP 到 build/kits，运行测试，并写 build/verification.json。最后一条在首次运行应返回 BLOCKED 并列出两份缺失报告。请 Claude 按 CLAUDE.md 实际分派审查。通过后运行以下命令，在该私人工作区的 exports 找到课程包。

~~~sh
python3 -m tutormax pack local/probability
~~~

再次使用同一份课例时可直接续用 local/probability。要做平行试验，给 demo 命令一个新目录名。想从自己的课开始，可对 Claude 说「用 Max 为我的课建工作区」，它会先用自然语言收集目标与材料。只带个人目标也能试用，导出记录相应的核对依据。

## 在普通聊天里试 Pro

解压选定课程和语言的 ZIP，将 01 粘进 Project instructions。把 02 至 08 开头的文件作为项目材料。第一次可以拿 07 里的原创例子当自定目标，发 03，确认范围后另开聊天用 04 做覆盖核对、用 05 独立解题，再回主聊天开始上课。已有本周课程原件时，由学生自行选择上传。

## 核验记录

普通测试覆盖包内每个成员、内容哈希、两门课的不同流程、缺报告、错项报告、输入变更、审查身份冲突与个人资料的导出边界。测试中构造的签核只在临时目录存活。原始 Max 课例交付为待审。文件与报告的对应关系可由程序核验，实际教材判断由审查者负责。

在本机有 Claude Code 和已构建的 study-hub 时，可以用两项可选检查重跑原网站下载函数并查询 Claude 实际发现的项目角色。后者只走本机初始化。

~~~sh
python3 scripts/verify.py --hub "/path/to/sites/econ-study-hub" --claude "/path/to/claude"
~~~

Node.js 只用于上述网站兼容检查。公开仓库地址、开源许可证、专业软件模块和网站上线由维护者另行决定。
