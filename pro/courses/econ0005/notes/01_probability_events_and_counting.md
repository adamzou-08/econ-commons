# S01 · Probability space、events、公理与counting

状态：用户Week 2参考笔记8页全文已读；浙大4e指定页已分析，计数与生日数值另独立核验。尚无本周正式slides全文，不能仅据参考笔记确认考核覆盖。

## 来源与版本

- 用户参考《Week 2 预习笔记：概率入门》PDF pp.1–8，属于参考笔记，不当成教授原始slides。
- 浙大《概率论与数理统计》第四版 PDF pp.13–19（印刷pp.3–9）；公式的OCR多处缺失，正式公式由定义重建。原页公式视觉核验另看QA记录。
- ECON0005 syllabus DOCX第24–31段给出教材、主题和考试范围说明；未注明年份，不擅自赋予2026/27版本号。

## 1. 核心定义与对象

**Sample space** Ω收集一次experiment的outcomes ω；**event** A是允许计算概率的outcomes集合。有限/可数模型通常取全部subsets；一般模型使用σ-algebra \(\mathcal F\subseteq\mathcal P(\Omega)\)，要求含Ω、对complement和countable union封闭。

**Probability measure** \(P:\mathcal F\to[0,1]\)满足非负、\(P(\Omega)=1\)、对两两disjoint的\(A_i\)有

\[
P\!\left(\bigcup_{i=1}^{\infty}A_i\right)=\sum_{i=1}^{\infty}P(A_i).
\]

有限模型可写\(P(A)=\sum_{\omega\in A}P(\{\omega\})\)。不能将这个逐点求和公式套到所有continuous distributions：每个singleton概率0仍可能整体概率1。

**Mutually exclusive**为两两无交；**exhaustive**为union=Ω；**partition**同时满足二者。Event complement相对于Ω定义。

## 2. 从公理推导基本公式

1. Ω与空集互不相交且union=Ω，有限additivity给\(1=1+P(\varnothing)\)，故\(P(\varnothing)=0\)。
2. \(\Omega=A\sqcup A^c\)，故\(P(A^c)=1-P(A)\)。
3. 若\(A\subseteq B\)，\(B=A\sqcup(B\setminus A)\)，故\(P(B)\ge P(A)\)。
4. \(A\cup B=A\sqcup(B\setminus A)\)，且\(P(B\setminus A)=P(B)-P(A\cap B)\)，所以

\[
P(A\cup B)=P(A)+P(B)-P(A\cap B).
\]

这里一般加法公式对所有events成立；“直接把两个概率相加”才要求disjoint。

## 3. Counting的适用条件与方法表

| 对象 | 规则 | 条件 |
|---|---|---|
| k个有序选择，每次n种 | \(n^k\) | replacement allowed；每位置选择数固定 |
| 从n取k并排序 | \(n!/(n-k)!\) | n个distinct objects，无replacement，0≤k≤n |
| 从n取k不排序 | \(\binom nk\) | 同一集合的k!种顺序应合并 |
| 重复类型的全排列 | \(n!/\prod_j n_j!\) | 各类型总数之和n |

计数本身不要求independence；把每条序列当作等概率、用\(|A|/|\Omega|\)求概率则必须有equal-likelihood模型。

## 4. 原创完整例子：先建sample space再选公式

8名学生抽3人组成无职位的study group，假设每个3人subset equally likely。样本空间大小\(\binom83=56\)。特定两人A、B都入选时，第三人从剩余6人选，favourable count6，故概率3/28。

若改为chair、secretary、treasurer三个distinct roles，样本空间\(8\cdot7\cdot6=336\)。A、B都入选：先选他们占两个roles的\(3\cdot2\)种，再从其余6人补最后role，共36种；36/336仍3/28。两种模型下事件相同且roles均匀时一致，是独立核验，而不是先猜答案。

Variation：若某人被优先挑选，equal-likelihood假设失效；仅知道组合数不能决定概率。

## 5. Birthday问题的完整逻辑

假设k个人的生日**independent且uniform**于d天。k≤d时no collision概率为

\[
P(\text{no collision})=\prod_{j=0}^{k-1}\frac{d-j}{d},\qquad
P(\text{collision})=1-\prod_{j=0}^{k-1}\left(1-\frac jd\right).
\]

k>d时collision概率1，不能把负阶乘写进公式。只说“没有双胞胎”不能代替independence。

d=365时，k=10的collision约0.116948，k=20约0.411438，k=23约0.507297。参考笔记p.7指出旧表中的两处差异；本项目独立重算了这三个值，尚未取得那份原始表核对印刷错误归属，因此只确认数值，不直接判定教授原文有误。

常见错：把“至少一对”当成“与某个指定人的生日相同”；后者仅比较k−1对。\(\binom k2/d\)是collision pairs的expected count，不是一般精确collision probability。

辅助：[3Blue1Brown · Bayes theorem](https://www.3blue1brown.com/lessons/bayes-theorem)（英语，下一节的条件概率预览；不补作本节counting的必需内容）。
