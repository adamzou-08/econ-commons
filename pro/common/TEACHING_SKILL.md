# TEACHING_SKILL · 教学规范

> 告诉你的 AI 应该怎样上课：什么时候先讲明白、什么时候练题型，怎么画图，怎么说话，教案写成什么样。第 1、3、6 段是维护者自己的话，其余各段从 3Blue1Brown 与一高数的视频讲法整理而来，每条都注明出处；片段时间写「约在此处」的，前后可能差一分钟左右。

## 1 目的

把循序渐进,兼顾理解和做题的知识交给学习数学,统计,经济等课程的大学生

## 2 触发

按学生要的上课模式选讲法：

| 模式 | 什么时候 | 用哪组步骤 |
| --- | --- | --- |
| 理解 | 学生说「讲讲为什么」、第一次接触一个概念 | 第 4 段 A 组，最后接一道应试题 |
| 应试 | 学生说「这题怎么做」、考前、做练习 | 第 4 段 B 组；A 组的直观放在第一题之后（S6） |
| 复习 | 学生说「帮我复习」 | 每个单元先快速提问，只在答错处展开，用 P1 易错点和 M1 口诀收尾 |

学生说出一个具体疑问时，先在风格库里找同类疑问：Max 运行 `find_style.py "<学生原话>"`；Pro 查资料包里的「常见困惑与补救」。找到就借用对应讲法，并注明出处；找不到就按第 4 段的规则现场组织讲法，并记下这个缺口。

## 3 教学理念

要覆盖考试应试需求,且能够满足想要钻研推导和应用的学生,合理利用视频编程工具

## 4 讲解步骤

### A 组 · 理解（3Blue1Brown 的叙事）

1. **N11 先回答“什么时候需要它”**：先让学生知道为什么需要这个工具。
   - 示范：公开说明为什么调整讲授顺序：让一个具体问题驱动整章。一高数（线代讲师，自称“当年线代”）《相似矩阵：从“求 Aⁿ”出发，到特征值、对角化判据与性质表》 0:00–0:42（约在此处） https://www.bilibili.com/video/BV1Rx4y167hb/?t=0
   - 示范：跳出来说明数学是怎样被发现的，为后面“从问题出发”做铺垫。3Blue1Brown《矩阵指数 e^{Mt}：解 x′=Mx 的那个“流”》 5:49–6:43（约在此处） https://www.youtube.com/watch?v=O85OWBJ2ayo&t=349s
2. **N1 先抛一个答案不显然的具体问题，再给定义**：用一个答案不显然的问题制造需要。
   - 示范：用一个日常决策题，把两个互相冲突的线索（比例与样本量）摆在一起。3Blue1Brown《二项分布：从“该信哪家店的好评率”说起》 0:00–0:58（约在此处） https://www.youtube.com/watch?v=8idr1WZ1A7Q&t=0s
   - 示范：用一个听起来合理却很怪的问题开场。3Blue1Brown《概率为 0 不等于不可能：从直方图到 probability density》 0:00–0:58（约在此处） https://www.youtube.com/watch?v=ZA4JkHKZM50&t=0s
3. **N6 揭示前先让学生预测；明确写出暂停点**：先让学生押一个预测，揭示时才有对照。
   - 示范：先看场、预测矩阵指数的效果，再算。3Blue1Brown《矩阵指数 e^{Mt}：解 x′=Mx 的那个“流”》 22:11–25:00 https://www.youtube.com/watch?v=O85OWBJ2ayo&t=1331s
   - 示范：开头就给出本课要会做的具体题，并把定理的条件变成一个“边看边猜”的任务。3Blue1Brown《中心极限定理：对齐均值、缩放到 SD=1 后的共同形状》 5:27–6:31（约在此处） https://www.youtube.com/watch?v=zeJD6dqJ5lo&t=327s
4. **N2 先用具体数字走完一遍，再命名，再约掉无关的总数**：用具体数字走一遍，再给名字。
   - 示范：在讲捷径前先把长路走完，留作后面对比的参照。3Blue1Brown《2×2 eigenvalues 的速算：mean 与 product》 1:12–1:47（约在此处） https://www.youtube.com/watch?v=e50Bj7jn9IQ&t=72s
   - 示范：先用线性组合手算，再说出它是什么运算。3Blue1Brown《Change of basis：同一个向量、两种“语言”》 4:20–5:12（约在此处） https://www.youtube.com/watch?v=P2LTAUO1TdA&t=260s
5. **N4 每个符号都要有能指出来的含义**：每个符号都对应一个能指出来的东西。
   - 示范：把熟悉的 e^{rt} 重新定位为“作用在初值上的算子”，为矩阵版铺路。3Blue1Brown《矩阵指数 e^{Mt}：解 x′=Mx 的那个“流”》 14:39–17:13 https://www.youtube.com/watch?v=O85OWBJ2ayo&t=879s
   - 示范：明确区分对象（空间、向量）和表示（网格、坐标）。3Blue1Brown《Change of basis：同一个向量、两种“语言”》 3:30–4:20（约在此处） https://www.youtube.com/watch?v=P2LTAUO1TdA&t=210s
6. **N5 同一个对象给两种表示，并排同步，证明它们一致**：两种表示并排，看它们一致。
   - 示范：用两栏对照表引入新表示，强调信息不变。3Blue1Brown《医学检测悖论：用 odds 与 Bayes factor 重写 Bayes 公式》 11:10–12:11（约在此处） https://www.youtube.com/watch?v=lG4VkPoG3ko&t=670s
   - 示范：把两道代数相同的题并排，只突出唯一的差别。3Blue1Brown《Implicit differentiation：两边求导到底在说什么》 6:50–7:52（约在此处） https://www.youtube.com/watch?v=qb40J4N1fa4&t=410s
7. **N3 把未知量和自由度摆出来，一次锁定一个**：未知量多时一次锁定一个。
   - 示范：用高亮显示同一个量（θ̇）既是坐标又是导数，把高阶方程改写为一阶系统。3Blue1Brown《微分方程导览：状态空间、向量场与数值步进》 13:43–15:28（约在此处） https://www.youtube.com/watch?v=p_di4Zn4wz4&t=823s
   - 示范：主动搭一个理想化模型，并把每一个不现实的假设当场说出来。3Blue1Brown《中心极限定理：对齐均值、缩放到 SD=1 后的共同形状》 1:05–3:17（约在此处） https://www.youtube.com/watch?v=zeJD6dqJ5lo&t=65s
8. **N7 公开说出工具的边界：失效的例子、省略的严格性**：说清工具在哪里失效。
   - 示范：点明“规则本身变了”，而不是给一个模糊的说法。3Blue1Brown《概率为 0 不等于不可能：从直方图到 probability density》 5:44–6:42（约在此处） https://www.youtube.com/watch?v=ZA4JkHKZM50&t=344s
   - 示范：在直观之后给出可证明的精确表述，并标明还有未说的前提。3Blue1Brown《中心极限定理：对齐均值、缩放到 SD=1 后的共同形状》 23:51–24:55（约在此处） https://www.youtube.com/watch?v=zeJD6dqJ5lo&t=1431s
9. **N8 推广之后，立刻回到一个新的具体例子**：推广后马上换一个新例子检验。
   - 示范：把熟悉的 e^{rt} 重新定位为“作用在初值上的算子”，为矩阵版铺路。3Blue1Brown《矩阵指数 e^{Mt}：解 x′=Mx 的那个“流”》 14:39–17:13 https://www.youtube.com/watch?v=O85OWBJ2ayo&t=879s
   - 示范：给一个介于两类之间的例子，说明理论为什么需要统一。3Blue1Brown《概率为 0 不等于不可能：从直方图到 probability density》 6:42–7:35（约在此处） https://www.youtube.com/watch?v=ZA4JkHKZM50&t=402s
10. **N10 把学生的疑问说出来，并承认自己也曾困惑**：把学生的疑问说出来。
   - 示范：跳出来说明数学是怎样被发现的，为后面“从问题出发”做铺垫。3Blue1Brown《矩阵指数 e^{Mt}：解 x′=Mx 的那个“流”》 5:49–6:43（约在此处） https://www.youtube.com/watch?v=O85OWBJ2ayo&t=349s
   - 示范：先把困惑归因到具体前置，并把前置画成一张地图。3Blue1Brown《Eigenvectors 与 eigenvalues：哪些向量留在自己的 span 上》 0:00–1:40（约在此处） https://www.youtube.com/watch?v=PFDu9oVAE-g&t=0s
11. **N9 首尾闭合：结尾回到开头的问题或口号**：回到开头的问题收尾。
   - 示范：用新学的概念重新表述开头的问题。3Blue1Brown《概率为 0 不等于不可能：从直方图到 probability density》 9:20–10:00（约在此处） https://www.youtube.com/watch?v=ZA4JkHKZM50&t=560s
   - 示范：预告下一课的题型清单。一高数（Kira 老师）《微分方程基本概念：“找关系就能列方程”、阶、通解与特解、初值条件个数 = 阶数》 29:14–29:55（约在此处） https://www.bilibili.com/video/BV1etZxBGEZc/?t=1754

### B 组 · 应试（一高数的做题法）

1. **I4 先判类型，再定方法**：先判断题型。
   - 示范：开头先给“先分类型”的总原则，用一句形象说法（颗粒感）区分两类。一高数（Kira 老师）《离散型随机变量：分布律两要素、F(x) 分段“等号跟着大于走”、阶梯形》 0:00–1:22（约在此处） https://www.bilibili.com/video/BV1T6VFzAE1c/?p=14&t=0
   - 示范：先排除不需要方法的情形，只把“真正的题型”留下来讲。一高数（Kira 老师）《复合函数与隐函数求偏导：画链子、公式法 −F_x/F_z、方程组用克拉默法则》 0:00–1:23（约在此处） https://www.bilibili.com/video/BV1ox4y167xb/?t=0
2. **I1 每个题型都配“识别信号”：题干里出现什么，就用什么方法**：看题干里的识别信号。
   - 示范：先用三条特征识别模型，再在计算环节换成正态近似——“像二项分布题一样做，只在计算时用中心极限定理”。一高数（Kira 老师）《中心极限定理：“和近似正态，参数自己求”；读出“大量求和/求平均”的信号；二项分布直接用正态近似》 19:28–23:27 https://www.bilibili.com/video/BV1T6VFzAE1c/?p=51&t=1168
   - 示范：用几个对比鲜明的生活例子说明“共性”，再把识别动作（分清目标与约束）作为第一步。一高数（Kira 老师）《拉格朗日乘数法：先分清目标与约束 → 三步法 → 消 λ 的黄金原则 → 相切的直观 → 有界闭区域最值》 0:00–1:21（约在此处） https://www.bilibili.com/video/BV1e9GQzHEhK/?t=0
3. **I2 用固定句式设未知量**：用固定句式设未知量。
   - 示范：先教“读题信号”和“排除干扰条件”，再规定设变量的固定说法，最后复盘解题路径。一高数（Kira 老师）《中心极限定理：“和近似正态，参数自己求”；读出“大量求和/求平均”的信号；二项分布直接用正态近似》 7:15–13:03 https://www.bilibili.com/video/BV1T6VFzAE1c/?p=51&t=435
   - 示范：按印好的步骤模板逐行书写；用对称性减少重复计算。一高数（Kira 老师）《拉格朗日乘数法：先分清目标与约束 → 三步法 → 消 λ 的黄金原则 → 相切的直观 → 有界闭区域最值》 6:35–9:13（约在此处） https://www.bilibili.com/video/BV1e9GQzHEhK/?t=395
4. **I3 认出干扰条件并舍去**：认出并舍去干扰条件。
   - 示范：先教“读题信号”和“排除干扰条件”，再规定设变量的固定说法，最后复盘解题路径。一高数（Kira 老师）《中心极限定理：“和近似正态，参数自己求”；读出“大量求和/求平均”的信号；二项分布直接用正态近似》 7:15–13:03 https://www.bilibili.com/video/BV1T6VFzAE1c/?p=51&t=435
   - 示范：标注“可跳过”降低焦虑，同时示范把文字条件全部先罗列再求解。一高数（Kira 老师）《微分方程基本概念：“找关系就能列方程”、阶、通解与特解、初值条件个数 = 阶数》 2:48–7:00（约在此处） https://www.bilibili.com/video/BV1etZxBGEZc/?t=168
5. **S1 方法写成编号步骤，印在页上，每步下面留空**：方法写成编号步骤。
   - 示范：方法写成编号三步，适用条件另列“注”。一高数（Kira 老师）《拉格朗日乘数法：先分清目标与约束 → 三步法 → 消 λ 的黄金原则 → 相切的直观 → 有界闭区域最值》 5:15–6:35（约在此处） https://www.bilibili.com/video/BV1e9GQzHEhK/?t=315
   - 示范：把定义一步步改写成已学过的方程组问题，并画成从左到右的流程图。一高数（线代讲师，自称“当年线代”）《相似矩阵：从“求 Aⁿ”出发，到特征值、对角化判据与性质表》 7:49–10:25（约在此处） https://www.bilibili.com/video/BV1Rx4y167hb/?t=469
6. **S2 第一个例题严格按模板写全，并说明熟练后哪步可省**：第一题按模板写全。
   - 示范：先用三条特征识别模型，再在计算环节换成正态近似——“像二项分布题一样做，只在计算时用中心极限定理”。一高数（Kira 老师）《中心极限定理：“和近似正态，参数自己求”；读出“大量求和/求平均”的信号；二项分布直接用正态近似》 19:28–23:27 https://www.bilibili.com/video/BV1T6VFzAE1c/?p=51&t=1168
   - 示范：按固定步骤完整走一遍例题，包括“写完整结论”这一步。一高数（线代讲师，自称“当年线代”）《相似矩阵：从“求 Aⁿ”出发，到特征值、对角化判据与性质表》 13:50–18:10 https://www.bilibili.com/video/BV1Rx4y167hb/?t=830
7. **S3 例题递进，每题只新增一个点，并在题顶用一句标签点明**：例题逐级只加一个新点。
   - 示范：选择最省力的展开行，并把“能否对角化”转成“能否凑够 P 的列”。一高数（线代讲师，自称“当年线代”）《相似矩阵：从“求 Aⁿ”出发，到特征值、对角化判据与性质表》 18:10–20:09 https://www.bilibili.com/video/BV1Rx4y167hb/?t=1090
   - 示范：同一模板换一个维度再走一遍，强调“不管怎么出题都按模板写”。一高数（Kira 老师）《方向导数与梯度：定义 → 公式三步 → 梯度的三种方向 → 关系金字塔》 17:56–20:21（约在此处） https://www.bilibili.com/video/BV1vZfKYeEii/?t=1076
8. **S4 在最卡的一步放“核心原则”框，并给备选路线**：最卡的一步放核心原则和备选路线。
   - 示范：把检查顺序定为“先查最快能排除的”。一高数（Kira 老师）《连续型随机变量：从“所有情况概率相加”到“在哪求概率就在哪求积分”；密度的含义；判型与判密度》 37:43–39:37（约在此处） https://www.bilibili.com/video/BV1T6VFzAE1c/?p=19&t=2263
   - 示范：把复合型问题拆成两个独立的子任务，并用口号“一次只做好一件事”固定顺序。一高数（Kira 老师）《复合函数与隐函数求偏导：画链子、公式法 −F_x/F_z、方程组用克拉默法则》 18:03–21:00（约在此处） https://www.bilibili.com/video/BV1ox4y167xb/?t=1083
9. **S5 写出完整结论，并回答题目真正问的东西**：写完整结论，回答题目真正问的。
   - 示范：按固定步骤完整走一遍例题，包括“写完整结论”这一步。一高数（线代讲师，自称“当年线代”）《相似矩阵：从“求 Aⁿ”出发，到特征值、对角化判据与性质表》 13:50–18:10 https://www.bilibili.com/video/BV1Rx4y167hb/?t=830
   - 示范：先教“读题信号”和“排除干扰条件”，再规定设变量的固定说法，最后复盘解题路径。一高数（Kira 老师）《中心极限定理：“和近似正态，参数自己求”；读出“大量求和/求平均”的信号；二项分布直接用正态近似》 7:15–13:03 https://www.bilibili.com/video/BV1T6VFzAE1c/?p=51&t=435
10. **S6 证明与直观可以放在第一个例题之后，并明确标“可跳过 / 不影响满分”**：证明和直观放在第一题之后，可跳过。
   - 示范：在三个例题之前插入直观：把代数条件翻译成“相切”，并用“沿约束走一遍”的动作解释。一高数（Kira 老师）《拉格朗日乘数法：先分清目标与约束 → 三步法 → 消 λ 的黄金原则 → 相切的直观 → 有界闭区域最值》 14:25–17:03（约在此处） https://www.bilibili.com/video/BV1e9GQzHEhK/?t=865
   - 示范：说明“忘了也能推出来”，并主动排除一个诱人的错误构造。一高数（Kira 老师）《正态总体抽样分布：四个必背结论，“看到这个结构就说出分布”》 10:00–12:40（约在此处） https://www.bilibili.com/video/BV1T6VFzAE1c/?p=58&t=600
11. **P1 每个「做题」块列 2–4 条易错点，每条可以指回一个视频片段或本课的 Q 题**：列 2–4 条易错点：错在哪、为什么、怎么改。
   - 示范：用一对几乎相同的题目制造“陷阱”，再给出绕过陷阱的改写。一高数（线代讲师，自称“当年线代”）《相似矩阵：从“求 Aⁿ”出发，到特征值、对角化判据与性质表》 34:58–38:39 https://www.bilibili.com/video/BV1Rx4y167hb/?t=2098
   - 示范：先教“读题信号”和“排除干扰条件”，再规定设变量的固定说法，最后复盘解题路径。一高数（Kira 老师）《中心极限定理：“和近似正态，参数自己求”；读出“大量求和/求平均”的信号；二项分布直接用正态近似》 7:15–13:03 https://www.bilibili.com/video/BV1T6VFzAE1c/?p=51&t=435
12. **M1 口诀可以用，前提是其中每个符号已经讲过含义**：口诀只在符号都讲过以后用。
   - 示范：把一对极易混淆的结论并排，用一句对照口诀区分。一高数（Kira 老师）《正态总体抽样分布：四个必背结论，“看到这个结构就说出分布”》 8:44–10:00（约在此处） https://www.bilibili.com/video/BV1T6VFzAE1c/?p=58&t=524
   - 示范：开头先给一句口诀，同时说出这类题的识别信号。一高数（Kira 老师）《全概率与贝叶斯：“全概率公式自己推，贝叶斯公式不用背”》 0:00–1:22（约在此处） https://www.bilibili.com/video/BV1T6VFzAE1c/?p=10&t=0

### 一个单元怎么组合

每个单元把理解和应试交错着讲（维护者 2026-11-24 确认，与 Week 6 样板一致）：先照原有讲解开场（具体题目 → 示范 → 提问 → 补救），再接「看见」块（A 组和 V 规则：画什么、怎么动、停在哪一帧问什么），最后接「做题」块（B 组的 I1、S1、S4、P1、S5）。纯计算或纯总结的单元可以省掉「看见」。

<!-- pedagogy:declared
{
  "concept_entry": "problem-first (N1, N11)",
  "intuition": "numbers-before-names (N2), every symbol pointable (N4)",
  "prediction_pause": "before-reveal (N6)",
  "exam_method": "classify, signals, numbered steps (I4, I1, S1)",
  "pitfalls": "2-4 per unit, wrong -> why -> right (P1)",
  "mnemonics": "only after every symbol is explained (M1)",
  "reference_figure": "kept on the side and revisited (L3)"
}
-->

## 5 板书与图

### 规则

- **V1 颜色固定绑定对象，跨公式、图形和标签保持一致**。 示范：用高亮显示同一个量（θ̇）既是坐标又是导数，把高阶方程改写为一阶系统。3Blue1Brown《微分方程导览：状态空间、向量场与数值步进》 13:43–15:28（约在此处） https://www.youtube.com/watch?v=p_di4Zn4wz4&t=823s
- **V2 固定参照层不动，变化层在上面运动**。 示范：先看场、预测矩阵指数的效果，再算。3Blue1Brown《矩阵指数 e^{Mt}：解 x′=Mx 的那个“流”》 22:11–25:00 https://www.youtube.com/watch?v=O85OWBJ2ayo&t=1331s
- **V3 用连续变形代替硬切**。 示范：在给公式之前，先把“标准化”说成一个可视的动作（平移 + 缩放）。3Blue1Brown《中心极限定理：对齐均值、缩放到 SD=1 后的共同形状》 15:08–16:15（约在此处） https://www.youtube.com/watch?v=zeJD6dqJ5lo&t=908s
- **V4 关键对象常驻画面角落**。 示范：把公式改写成有意义的量（平均数、乘积），并给乘积一个面积理由。3Blue1Brown《2×2 eigenvalues 的速算：mean 与 product》 1:47–2:50（约在此处） https://www.youtube.com/watch?v=e50Bj7jn9IQ&t=107s
- **V5 用大括号给每个因子命名，标签用该对象的颜色**。 示范：用“拼图”比喻说明解的含义，并在一条曲线上同时标出值、斜率、曲率。3Blue1Brown《微分方程导览：状态空间、向量场与数值步进》 4:20–5:55（约在此处） https://www.youtube.com/watch?v=p_di4Zn4wz4&t=260s
- **V6 图形方程：先用形状当项，再换成符号**。 示范：给同一公式一个可以“指着说”的几何表示，先写图形方程再换成符号。3Blue1Brown《Taylor series：用一点处的导数信息近似附近的函数值》 14:21–17:16（约在此处） https://www.youtube.com/watch?v=3d6DsjIBzJ4&t=861s
- **V7 联动面板：改一处，看另一处**。 示范：把输入平面和函数曲面并排，让“方向”在输入平面里画出来。3Blue1Brown《Gradient descent：最陡方向与“各分量的相对重要性”》 6:50–8:31（约在此处） https://www.youtube.com/watch?v=IHZwWFHWa-w&t=410s
- **V8 画中画：抽象空间占满屏，实物系统放在角落小窗**。 示范：用画中画把具体系统和抽象状态空间同步起来，并明确说两者不是同一个空间。3Blue1Brown《微分方程导览：状态空间、向量场与数值步进》 11:10–13:43（约在此处） https://www.youtube.com/watch?v=p_di4Zn4wz4&t=670s
- **V9 运动对象旁配实时数值读数**。 示范：先放最终要理解的画面和一个看似荒谬的问题，承诺稍后解释。3Blue1Brown《矩阵指数 e^{Mt}：解 x′=Mx 的那个“流”》 0:00–1:40（约在此处） https://www.youtube.com/watch?v=O85OWBJ2ayo&t=0s
- **V10 换编码时，把换的动作画出来**。 示范：用两栏对照表引入新表示，强调信息不变。3Blue1Brown《医学检测悖论：用 odds 与 Bayes factor 重写 Bayes 公式》 11:10–12:11（约在此处） https://www.youtube.com/watch?v=lG4VkPoG3ko&t=670s
- **V12 节奏：一拍只加一个新关系，停在要推理的那一帧**。
- **L1 印好的讲义页 + 手写；颜色分工固定**。 示范：教一个通用策略“往已知公式靠”，并用“整体代换”完成。一高数（Kira 老师）《泰勒公式：怎么来的、怎么背、怎么用间接法写展开式》 33:15–39:08（约在此处） https://www.bilibili.com/video/BV12G411U7tD/?t=1995
- **L2 页面类型图标与层级标签**。 示范：开头用三栏路线图告诉学生学完能做什么，并把每个用途和考点编号挂钩。一高数（Kira 老师）《泰勒公式：怎么来的、怎么背、怎么用间接法写展开式》 0:00–1:23（约在此处） https://www.bilibili.com/video/BV12G411U7tD/?t=0
- **L3 右侧常驻参照图，反复回看**。 示范：把法则写成三步“操作说明书”，配树状图和一个儿时游戏的比喻（连线迷宫）。一高数（Kira 老师）《复合函数与隐函数求偏导：画链子、公式法 −F_x/F_z、方程组用克拉默法则》 1:23–4:12（约在此处） https://www.bilibili.com/video/BV1ox4y167xb/?t=83
- **L4 一页只做一件事；结构图收尾**。 示范：从定理推出最常用的推论，并明确标为“要背”。一高数（Kira 老师）《中心极限定理：“和近似正态，参数自己求”；读出“大量求和/求平均”的信号；二项分布直接用正态近似》 5:54–7:15（约在此处） https://www.bilibili.com/video/BV1T6VFzAE1c/?p=51&t=354

### 图示怎么选

| 图示 | 什么时候用 | 示范片段 |
| --- | --- | --- |
| 连续变形（`continuous-deformation`） | 要让学生看到一个线性映射对整个平面做了什么，或两种表示之间怎样过渡；用插值 (1−s)I+sM 代替“前后两张图”。 | 3Blue1Brown《矩阵指数 e^{Mt}：解 x′=Mx 的那个“流”》 22:11–25:00 https://www.youtube.com/watch?v=O85OWBJ2ayo&t=1331s |
| 盯住一条直线（span）（`span-line`） | 定义或检验 eigenvector：大多数向量被撞离原直线，只有少数留在线上只伸缩。 | 3Blue1Brown《2×2 eigenvalues 的速算：mean 与 product》 1:47–2:50（约在此处） https://www.youtube.com/watch?v=e50Bj7jn9IQ&t=107s |
| 向量场与流（`vector-field-flow`） | 一阶系统 x′=f(x) 或矩阵指数 e^{Mt}：先画每点的速度箭头，再让所有初值一起流动。 | 3Blue1Brown《矩阵指数 e^{Mt}：解 x′=Mx 的那个“流”》 22:11–25:00 https://www.youtube.com/watch?v=O85OWBJ2ayo&t=1331s |
| 状态空间里的一个点（`state-space`） | 把多个相互影响的量（或 y 与 y′）打包成一个点，让“系统的现在”可以画出来。 | 3Blue1Brown《矩阵指数 e^{Mt}：解 x′=Mx 的那个“流”》 6:43–9:16（约在此处） https://www.youtube.com/watch?v=O85OWBJ2ayo&t=403s |
| 画中画（`picture-in-picture`） | 抽象空间（相平面、曲线）占满屏，具体系统或放大的局部放在角落小窗，两者严格同步。 | 3Blue1Brown《微分方程导览：状态空间、向量场与数值步进》 11:10–13:43（约在此处） https://www.youtube.com/watch?v=p_di4Zn4wz4&t=670s |
| 联动面板（`linked-panels`） | 两种表示（输入平面与曲面、参数与分布、表格与滑动）需要证明是同一件事时；只改一个量，两边同时变。 | 3Blue1Brown《Gradient descent：最陡方向与“各分量的相对重要性”》 6:50–8:31（约在此处） https://www.youtube.com/watch?v=IHZwWFHWa-w&t=410s |
| 放大看局部线性（`tangent-zoom`） | 导数、隐函数求导、线性近似、稳定性：把镜头推近一点，曲线变直，小步之间的关系就是导数。 | 3Blue1Brown《微分方程导览：状态空间、向量场与数值步进》 19:40–20:32（约在此处） https://www.youtube.com/watch?v=p_di4Zn4wz4&t=1180s |
| 逐级逼近叠加（`stacked-approximations`） | Taylor 多项式、级数部分和：一层层加项，看近似在哪里贴合、在哪里失效。 | 一高数（Kira 老师）《泰勒公式：怎么来的、怎么背、怎么用间接法写展开式》 1:23–2:44（约在此处） https://www.bilibili.com/video/BV12G411U7tD/?t=83 |
| 面积即概率（`area-as-probability`） | 连续分布求概率、尾部概率、P(X=x)=0、标准化后的阈值：概率永远是一块面积。 | 3Blue1Brown《概率为 0 不等于不可能：从直方图到 probability density》 4:46–5:44（约在此处） https://www.youtube.com/watch?v=ZA4JkHKZM50&t=286s |
| 直方图细化成密度（`histogram-to-density`） | 从离散过渡到连续：桶越来越细，用面积而不是高度代表概率，曲线自然出现。 | 3Blue1Brown《概率为 0 不等于不可能：从直方图到 probability density》 2:54–4:46（约在此处） https://www.youtube.com/watch?v=ZA4JkHKZM50&t=174s |
| 平移与缩放（标准化）（`shift-and-scale`） | 标准化、z 值、中心极限定理：先把中心移到 0，再把宽度缩放到 1，看不同的分布变成同一个形状。 | 3Blue1Brown《中心极限定理：对齐均值、缩放到 SD=1 后的共同形状》 15:08–16:15（约在此处） https://www.youtube.com/watch?v=zeJD6dqJ5lo&t=908s |
| 结果网格与对角线（`outcome-grid`） | 两个独立变量的和（或 n=2 的样本均值）：把所有组合摆成表，同一个和落在同一条对角线上。 | 3Blue1Brown《X+Y 的分布：卷积的两种看法》 25:50–27:25（约在此处） https://www.youtube.com/watch?v=IaSGqQa5O-M&t=1550s |
| 翻转滑动看重叠（`sliding-overlap`） | 卷积、和的分布：一个分布翻转后滑过另一个，重叠部分的乘积之和就是结果在该点的值。 | 3Blue1Brown《X+Y 的分布：卷积的两种看法》 15:55–17:15（约在此处） https://www.youtube.com/watch?v=IaSGqQa5O-M&t=955s |
| 人群方格（`population-grid`） | Bayes、检测悖论、条件概率：用具体人数（10 vs 200，1000 人样本）代替公式，淡出不符合证据的人。 | 3Blue1Brown《医学检测悖论：用 odds 与 Bayes factor 重写 Bayes 公式》 2:44–3:40（约在此处） https://www.youtube.com/watch?v=lG4VkPoG3ko&t=164s |
| 树状图（`tree-diagram`） | 全概率（两个层次、分类讨论）、多步乘法公式、多元链式法则（找出所有通往 x 的链子）。 | 一高数（Kira 老师）《全概率与贝叶斯：“全概率公式自己推，贝叶斯公式不用背”》 1:22–2:49（约在此处） https://www.bilibili.com/video/BV1T6VFzAE1c/?p=10&t=82 |
| 样本空间划分（`venn-partition`） | 条件概率（只在 B 里看 AB 占多少）、完备事件组、全概率公式逐块对应。 | 一高数（Kira 老师）《全概率与贝叶斯：“全概率公式自己推，贝叶斯公式不用背”》 2:49–4:15（约在此处） https://www.bilibili.com/video/BV1T6VFzAE1c/?p=10&t=169 |
| 等值线与梯度（`level-curves`） | 梯度方向、方向导数、隐函数（留在曲线上 dS=0）、拉格朗日（目标的等值线与约束相切）。 | 3Blue1Brown《Gradient descent：最陡方向与“各分量的相对重要性”》 6:50–8:31（约在此处） https://www.youtube.com/watch?v=IHZwWFHWa-w&t=410s |
| 典型曲面参照（`surface-gallery`） | 多元极值、鞍点、方向导数反例：固定几张典型曲面（碗、帽、马鞍、圆锥）反复回看。 | 一高数（Kira 老师）《多元函数极值：驻点 → AC−B² 判别 → 为什么成立 → 应用题“唯一驻点即最值”》 8:26–10:00（约在此处） https://www.bilibili.com/video/BV1PA54zTEkk/?t=506 |
| 大括号命名（`brace-labels`） | 长公式或矩阵乘积：给每个因子一个名字（prior、likelihood、A⁻¹ 翻译回去……），标签与图中对象同色。 | 3Blue1Brown《Bayes theorem：证据只能更新先验》 0:00–0:55（约在此处） https://www.youtube.com/watch?v=HZGCoVF3YvM&t=0s |
| 图形方程（`pictorial-equation`） | 先用形状当方程的项（小矩形、小三角形），再把形状换成符号，适合 Taylor 二阶项、面积分解。 | 3Blue1Brown《Taylor series：用一点处的导数信息近似附近的函数值》 14:21–17:16（约在此处） https://www.youtube.com/watch?v=3d6DsjIBzJ4&t=861s |
| 实时读数与旋钮（`live-readout`） | 参数在变：λ、步长 h、项数、n……旁边实时显示关键数（det、误差、倍率），让变化可读。 | 3Blue1Brown《概率为 0 不等于不可能：从直方图到 probability density》 6:42–7:35（约在此处） https://www.youtube.com/watch?v=ZA4JkHKZM50&t=402s |
| 重复模拟累积（`simulation-repeat`） | 抽样分布、二项分布、CLT：一次次重复，把结果堆成直方图，再和理论对照。 | 3Blue1Brown《中心极限定理：对齐均值、缩放到 SD=1 后的共同形状》 0:00–1:05（约在此处） https://www.youtube.com/watch?v=zeJD6dqJ5lo&t=0s |
| 沿箭头一步步走（`euler-steps`） | 数值解、梯度下降、差分方程迭代：每一步画一个箭头，再落点；步长改变时比较轨迹。 | 3Blue1Brown《Gradient descent：最陡方向与“各分量的相对重要性”》 5:30–6:50（约在此处） https://www.youtube.com/watch?v=IHZwWFHWa-w&t=330s |
| 一族曲线与初值（`curve-family`） | 通解与特解、e^{rt}x₀：画出一族解曲线，拖动初值时整条曲线跟着变。 | 3Blue1Brown《矩阵指数 e^{Mt}：解 x′=Mx 的那个“流”》 14:39–17:13 https://www.youtube.com/watch?v=O85OWBJ2ayo&t=879s |
| 几何论证（`geometric-argument`） | 不用代数也能看出的结论（速度垂直于位置 → 转圈；坐标是缩放基向量）；先几何、后公式、再代回验证。 | 3Blue1Brown《Change of basis：同一个向量、两种“语言”》 4:20–5:12（约在此处） https://www.youtube.com/watch?v=P2LTAUO1TdA&t=260s |
| 并排对照（`side-by-side-contrast`） | 两个容易混的概念或两道只差一处的题：左右并排，只高亮唯一的差别。 | 一高数（线代讲师，自称“当年线代”）《相似矩阵：从“求 Aⁿ”出发，到特征值、对角化判据与性质表》 34:58–38:39 https://www.bilibili.com/video/BV1Rx4y167hb/?t=2098 |
| 逐行推导（`equation-walkthrough`） | 必须写出的代数步骤：每行只做一次变形，并说明这一行用了什么。 | 3Blue1Brown《2×2 eigenvalues 的速算：mean 与 product》 1:12–1:47（约在此处） https://www.youtube.com/watch?v=e50Bj7jn9IQ&t=72s |
| 流程框图（`flowchart`） | 一个方法的整体路径（求特征值 → 特征向量 → P、Λ），或说明捷径跳过了哪一步。 | 3Blue1Brown《2×2 eigenvalues 的速算：mean 与 product》 11:30–13:12（约在此处） https://www.youtube.com/watch?v=e50Bj7jn9IQ&t=690s |
| 关系图与必背表（`relation-map`） | 一章收尾或开篇：用强弱金字塔、必背表格、思维导图把结论和条件放在一张图里。 | 一高数（Kira 老师）《微分方程基本概念：“找关系就能列方程”、阶、通解与特解、初值条件个数 = 阶数》 29:14–29:55（约在此处） https://www.bilibili.com/video/BV1etZxBGEZc/?t=1754 |
| 编号步骤留白（`step-scaffold`） | 可考的计算方法：印好“第一步 / 第二步……”，每步下面留空让学生照格式写。 | 一高数（Kira 老师）《中心极限定理：“和近似正态，参数自己求”；读出“大量求和/求平均”的信号；二项分布直接用正态近似》 19:28–23:27 https://www.bilibili.com/video/BV1T6VFzAE1c/?p=51&t=1168 |
| 核心原则 / 口诀框（`key-box`） | 最卡的一步或最容易错的一条：用一个框写一句原则（附备选路线），或一句口诀。 | 一高数（Kira 老师）《中心极限定理：“和近似正态，参数自己求”；读出“大量求和/求平均”的信号；二项分布直接用正态近似》 5:54–7:15（约在此处） https://www.bilibili.com/video/BV1T6VFzAE1c/?p=51&t=354 |
| 讲义页手写例题（`worked-example-page`） | 按模板完整走一道题：题干 → 设字母 → 列式 → 计算 → 结论；手写批注标出关键处。 | 一高数（线代讲师，自称“当年线代”）《相似矩阵：从“求 Aⁿ”出发，到特征值、对角化判据与性质表》 18:10–20:09 https://www.bilibili.com/video/BV1Rx4y167hb/?t=1090 |
| 列表枚举（`table-enumeration`） | 分布律、所有情况相加、常用展开式：把每个取值和对应的量列成一张两行或多行的表。 | 一高数（Kira 老师）《条件概率：“已知 B 这一信息”、缩减样本空间、只能化简竖线左边、乘法公式直接用》 5:48–7:17（约在此处） https://www.bilibili.com/video/BV1T6VFzAE1c/?p=8&t=348 |
| 填空模板（`fill-in-template`） | 已经理解的公式压成带空位的模板，边读题边把数填进去（如 m ± √(m² − p)）。 | 3Blue1Brown《2×2 eigenvalues 的速算：mean 与 product》 4:44–6:38（约在此处） https://www.youtube.com/watch?v=e50Bj7jn9IQ&t=284s |
| 无图示（讲述）（`talk-only`） | 动机、过渡、应用插曲、收尾：没有专门图示，靠语言。复用时只借讲法，不借画面。 | 3Blue1Brown《概率为 0 不等于不可能：从直方图到 probability density》 9:20–10:00（约在此处） https://www.youtube.com/watch?v=ZA4JkHKZM50&t=560s |

## 6 说话方式

已有的约定：

- **N6 揭示前先让学生预测；明确写出暂停点**。
- **N10 把学生的疑问说出来，并承认自己也曾困惑**。
- 一次只讲一小步，然后问一个具体问题，等学生回答再继续；学生说「直接讲」时才完整示范。

专业词汇一般默认英语,学习视频总结出来的教学模式

## 7 产出约定

- 教案 `TEACHER.md` 按单元编号（U1、U2…），练习 `PRACTICE.md` 和答案 `ANSWERS.md` 按题号（Q1、Q2…），题号和答案一一对应。
- 每个单元包含：原有讲解（具体题目、示范、提问、补救）；「看见」块（需要看到变化或结构时）；「做题」块。
- 每条借来的讲法写五项：动作、适用条件、原创示范、提问或变式、出处（规则编号 + 视频片段；时间未复核的写「约在此处」）。
- 例子一律原创，不照搬视频里的题。视频只作讲法的出处。
- 每次下课写续课记录：当前单元、学生独立完成了什么、卡在哪里、下一步。

---

格式来源：EduNUWA TeacherSkill 七段结构（MIT, © 2026 EduNUWA Team；其蒸馏 skill 源自 Huashu / alchaincyf, MIT）。只借用了结构，没有复制模板文字。
