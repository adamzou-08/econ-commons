# 在关键一步用图讲清楚

## 备课

`next --brief` 的 `write_lesson` 阶段给出 `teaching_tools.suggested`，每项包含 `target` 和 `kind`。`action` 给出使用提示。只在学生选了 SymPy 且能在当前 Python 中发现它时，才给出 `algebra`。遇到 `unknown`、无法加载或定义域存疑，回到原式逐步核实。建议仅从目标文字推导，需要备课者确认本题是否合适、数据是否齐全。没有合适的图就直接讲。内置图只用 Python 标准库，独立于选配工具。

用课程里的实际数字调用。下方为自拟例子。命令的语言取自该包的 `scope.json`，不再问一次。默认最近一包。

```sh
python3 -m tutormax aid COURSE phase --pack 01 --unit U1 --A '0.7,-0.45;0.45,0.7' --x0 '4,0' --slider 'a11=0.4:1.32' --json
python3 -m tutormax aid COURSE grid --pack 01 --unit U2 --prior 0.1 --sens 0.9 --spec 0.9 --n 1000 --labels '会购买,不会购买,点击,没点击' --json
python3 -m tutormax aid COURSE density --pack 01 --unit U3 --dist normal --from=-1 --to=1 --json
```

- `phase` 支持二维仿射系统，`--mode diff`（默认）或 `ode`、`--A`、`--b`、`--x0`、`--steps`（1 至 20）、`--names`、`--slider`。连续时间轨迹由数值方法近似。非线性模型的局部线性化须讲清适用范围。
- `grid` 给出条件概率人数方格，`--prior` 是基准率，`--sens` 是事件发生时出现信号的概率，`--spec` 是事件不发生时不出现信号的概率。`--n` 取 10 到 2500。整格数会取整。若原始概率与格数结果有差异，`calculations` 中另给按概率算的值。把滑块移到没有符合条件的人时，页面区分取整和条件概率未定义。
- `density` 显示 `--from` 与 `--to` 之间的概率，至少给一端。`normal` 用 `--mu`、`--sigma`，`uniform` 用 `--lo`、`--hi`，`exp` 用 `--rate`。可选 `--names` 指定变量名。无穷端点或超出滑块范围时只给静态图，防止滑块改变题意。负数可用 `--from=-1` 形式传递。

## 教学和复核

1. 读返回的 `unit`、`id`、`params`、`calculations`，把 `snippet` 的两行原样放在对应 `## U1` 等主线位置。先请学生预测，说清要看什么，指出图上的数如何解释结论，随后安排一个只改一个量的问题。只需粘贴两行，无需手工复制图片。
2. 同一组参数和同一语言重复生成得到相同的 `folder`。目录名含单元、类别和内容摘要。目录内有 `figure.svg`、可选离线 `figure.html` 和 `readings.json`。只允许固定参数，拒绝目录跳转、链接文件、错误编号、错误读数和篡改。删去引用时旧图保留在本机，不进入快照或导出。
3. `request` 的覆盖与数学审查收到 `aid_readings`，路径相对课程根目录。用读数及参数复算，无需读 SVG。检查讲解步骤的审查员只看教案。三种内置编号 `vector-field-flow`、`population-grid`、`area-as-probability` 必须有对应图和读数。带精简讲法附录时同时核对 Pro 台账。其他非图教具仍能使用。
4. `check` 和 `pack` 均从读数参数重新计算，按字节核对图和读数，核对教案中的单元、编号、路径和读数行。每项都计入审查快照。数字和图重新生成后需重审。ZIP 只带用到的图和离线交互页，连同开课提示，不带本机读数文件或原始资料。未引用图的旧包结构不变。
5. 机器核对限于受管图与指定的读数行。对公式如何转为参数、正文其他句子、图是否真的帮助理解，仍需人工或审查员判断。图中的参数若不来自课程，必须明确标出是示例。
