# 从现有工程迁移和对接网站

| 来源 | 这次实际采用的内容 |
| --- | --- |
| 11 月 20 日接力前的归档 | TUTORING_WORKFLOW.md 与 PEDAGOGY/ECON0010_WORKFLOW.md 中的双线授课、两门课的范围差异、逐单元教学与续课记录。Week 6 的验算/封包脚本提供了独立复算、明确成员与解包回读的先例。 |
| Claude 接力后的 sites/econ-study-hub | 两份 courses/<id>/course.json 中的课程码、短码、课程名和主题的 slug、中文名、英文名。Pro 的 34 个导航主题由这两个文件按字段提取。build.py、starter.py 和 template.html 确定下载数据格式。 |
| 接力后的 planning/PLAN_MAX_PRO.md | 将孵化中的 Max 建议缩为一个可独立审计的课例。最终模块边界、公共 API、教学风格试教和专业软件仍由 Claude 定稿。 |
| 此 demo 新写 | Pro 中英启动指令、课程示例、复查文案、网站适配、通用 Max 审查与封包、两个只读角色和测试。公共素材来自列名的文件，课程页来源字段、私人练习笔记、原始笔记及聊天均在 demo 之外。 |

## Pro 的网站接口

在仓库根目录运行 `python3 scripts/build_pro.py`。build/site/f/starter/<course>/migration-demo/ 是各课程可随站部署的静态文件树。build/site/catalogue-fragment.json 包含三块数据。

| 数据 | 原站怎样用 |
| --- | --- |
| starter[econ0005 / econ0010] | 逐项提供 path、name、name_en、zh、en、kind、lang、size。原站的 starterFiles 按界面语言挑选，starterZip 组合文件，fname 负责翻译 ZIP 成员名。 |
| courses[课程].instructions 和 prep_prompt | 原站复制 Project 指令以及根据课程、周次和语言生成备课提示。两课继续走本来的页面入口。 |
| docs | 保留 e05-formulas / e10-formulas 等已有阅读入口，给 demo 新文档分配稳定键。旧 Pro 目录的阅读键在替换时同步更新。 |

Claude 若采纳这套资源，可在自己的试验分支用以下函数组装 catalogue。示例从本仓库根目录运行。函数返回新对象，仅替换 Pro 相关字段。构建阶段还需将上述 migration-demo/ 资产放进新的站点输出目录。原站 build.py 会重新生成 dist，接入应落在 catalogue 序列化之前。正式切换后另行复核发布资产清单，防止旧的私人笔记还以静态文件存在。原页面的第五步覆盖按钮使用内置 COVER_PROMPT；包内 04、05 已可直接使用，按钮的展示和接线留给前端负责人。

~~~python
import json
from pathlib import Path
from scripts.site_bridge import with_pro

fragment = json.loads(Path("build/site/catalogue-fragment.json").read_bytes())
candidate_catalogue = with_pro(catalogue, fragment)
~~~

`python3 scripts/verify.py --hub <study-hub>` 会读取已有 dist/index.html 的实际 catalogue，在内存中应用同一函数，运行现有 template.html 里的下载、翻译和备课函数，并将四组成员逐字节与预构建 ZIP 比对。检查覆盖按钮选了哪些文件以及文件内容。Artifact 服务的保存确认窗口和真实学生授课需要在相应账户中体验。

## Max 与 GitHub

Max 在同一个独立 Git 工程内运行，只需本机 Python 标准库和学习者可用的代理。Max 的现有网页入口由 Claude 维护。build/release.json 的 max 段记录本机 demo 的状态、角色和入口。repo_url、release_tag 留空，待维护者建远端并决定发布版本后填写。

可把这个仓库推到一个新的私有 GitHub 仓库；推送的对象是这里的 main 分支。build/ 可以从源码重建，local/ 和新建课程工作区有 Git 忽略规则。只带公开导航元数据和原创固定示例即可复现，无需访问旧归档、原站或私人课程输入。有意做公开发行时，再决定许可证和正式纳入哪些资料。这个 demo 的交接包已经包含可直接打开的四份 Pro ZIP。

## 这版验到哪里

双审按同一内容指纹工作。程序检查独立会话标识是否与作者及另一个角色区分、目标和题号是否齐全、出处和 U/Q 是否存在，以及资料改动后报告是否过期。判断页码上的内容、解题对错和审查者的真实独立性依赖模型与审计记录。自动测试覆盖故障报告的拦截，原创概率例子另用有限集合独立计算过。实际 Claude 内容签核、真实学生试教、风格评分与公开发布留给接力验收。
