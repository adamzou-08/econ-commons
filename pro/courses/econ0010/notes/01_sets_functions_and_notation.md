# M01 · Sets、functions 与课程记号

状态：Frank Week 2 指定页已分析，关键定义的原页已抽查；不是整份60页课件分析完成。

## 来源与边界

- Frank Week 2，PDF pp.2–5；p.3原图已核对。，原件：Week 2。p.5术语原图已于本轮核查，课程约定与标准定义分别记录。
- AMET PDF p.8自述依据2025/26并保留部分2024/25内容；它的周次不能替代2026/27 Moodle。
- 下文正式定义与反例由本项目重写；不把课程中的简化表述推广为一般数学定理。

## 1. 新概念、定义和条件

**Set** 不计次序、不重复元素；**list / tuple / vector** 有坐标次序，重复值有意义。例如两个学生的成绩相同，数据list仍有两个观测，不应去重。

\[
x\in A,\qquad A\subseteq B\iff (x\in A\Rightarrow x\in B).
\]

\(\varnothing\subseteq A\)，且 \(A\subseteq A\)。Frank使用\(\subset\)包含相等的情况；本库用\(\subseteq\)避免与proper subset混淆。

\[
A\cup B=\{x:x\in A\text{ or }x\in B\},\qquad
A\cap B=\{x:x\in A\text{ and }x\in B\}.
\]

**Power set** \(\mathcal P(A)=\{B:B\subseteq A\}\)。若\(|A|=n<\infty\)，则\(|\mathcal P(A)|=2^n\)：对每个元素独立选择“放入/不放入”，共n次二选一。

**Function** \(f:X\to Y\) 对每个\(x\in X\)给出唯一\(f(x)\in Y\)。X是domain，Y是codomain，实际像集为

\[
f(X)=\{f(x):x\in X\}\subseteq Y.
\]

**Injection / surjection / bijection** 分别对应不同输入不撞值、覆盖整个codomain、两者同时成立。Inverse function在给定domain/codomain之间存在，当且仅当bijection。

Frank的**map**允许多值或未对整个起始集合定义，比一般教材中map=function的约定更宽；读题时注明采用哪一种。p.5把range与codomain并称，且出现“complement of the domain”措辞；本库不把它理解成集合补集。补集必须相对于同一ambient set定义，输出集合并非输入集合的补集。

## 2. Countability 与 discrete 的区别

Frank p.3明确说是working definition，以能列举的集合为主要对象。标准意义：finite set大小在\(\mathbb N\)；countably infinite set大小记\(\aleph_0\)，没有最大的自然数标签。不能对无限枚举写“最大标签等于某个自然数”。

在通常实数拓扑中，**discrete subset**要求每点有邻域与该集合只交于这一点；\(\mathbb Q\)可数，却不是这种意义的discrete subset，因为每个有理数附近还有其他有理数。课程的工作用语与这个定义分开保存。

## 3. 方法选择

先问对象是元素、集合还是有序坐标。元素关系用\(\in\)，集合包含用\(\subseteq\)。求range时：固定domain→计算输出→如果目标是像集才去重。判断inverse：先检查domain限制是否让输入可唯一恢复，再检查codomain是否等于像集。

## 4. 原创完整例子

设\(X=\{-2,-1,0,1,2\}\)，\(Y=\{0,1,2,3,4\}\)，\(f(x)=x^2\)。

1. 按X所列次序形成输出list为\((4,1,0,1,4)\)，长度5。
2. 像集\(f(X)=\{0,1,4\}\)，大小3；其与codomain Y不同。
3. \(f(-1)=f(1)\)，所以不是injection；2和3没有原像，所以不是surjection。
4. 改为\(X_+=\{0,1,2\}\)，\(Y_+=\{0,1,4\}\)，同一公式成为bijection，inverse为\(\sqrt y\)。
5. 若只限制X、不改变原Y，虽injection却仍非surjection；不能直接声称\(f:X_+\to Y\)有双侧inverse。

变式：把Y改成\(\mathbb R\)，哪些结论变？injection取决于X与规则，surjection与inverse则依赖codomain。

## 5. 常见错误与联系

- \(1\in\{1,2\}\)，但\(\{1\}\subseteq\{1,2\}\)；\(1\)和\(\{1\}\)对象类型不同。
- 两个有限集合的union只保留一次重复元素；对sample去重会改变统计量。
- Matrix的坐标顺序对应明确变量；交换商品顺序需要同时交换相应坐标/矩阵行列。
- Probability中的event是sample space的子集，不是概率数字。

辅助：[3Blue1Brown · Vectors](https://www.3blue1brown.com/lessons/vectors)（英语，侧重vector的坐标/几何意义；不作为本节set theory定义的来源）。
