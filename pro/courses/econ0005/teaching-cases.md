# 教学案例 · ECON0005

每个案例写明适用的学生卡点、讲解顺序、原创例子和使用边界。

## TM-PROB-001 · 先构造 outcome，再推导 counting 公式

**主题**：Counting、Multiplication principle、Permutation、Combination、Equiprobable outcomes、计数、排列、组合

**做法**：先让学生说清一个 outcome 怎样逐阶段产生，再数每阶段选择；由同一结果被数了几次解释 factorial 与 combination 的分母。

1. 定义正在计数的对象
2. 逐阶段构造一个 outcome
3. 检查顺序和重复是否重要
4. 计算 ordered outcomes
5. 用统一重复次数连接 unordered outcomes
6. 做边界与概率模型检查

**学生卡点**：

只凭题目关键词选 permutation 或 combination，不知道何时除以 factorial，或未确认等可能就用有利结果数除以总数。

**原创例子**：

从 6 位学生中选两位组成无职务小组。先按先后选，得到 \(6\times5=30\) 个 ordered pairs；同一个小组被数了 \(2!=2\) 次，所以有

\[
\binom{6}{2}=\frac{6\times5}{2!}=15.
\]

变式只增加 chair 与 secretary 两个不同职务，此时顺序代表不同结果，答案为 30，不能再除以 \(2!\)。

**检查问题**：

为什么原题恰好每个小组都被数两次？如果阶段选择数随路径变化，还能直接乘一组固定数字吗？如果结果不等可能，计数比还能当 probability 吗？

**适用与边界**：

Counting 的乘法原理并不要求随机事件 independent；计算概率时的乘法规则需要另查条件。固定阶段乘积需要每个合法前缀拥有相同的下一阶段选择数；除以 k! 需要每个无序结果的重复计数相同。Birthday problem 的 independence 与 uniformity 必须另行说明。

- 参考：[Lecture 4: Counting](https://ocw.mit.edu/courses/6-041sc-probabilistic-systems-analysis-and-applied-probability-fall-2013/resources/lecture-4-video-1/)

## TM-PROB-002 · 通过限制与重新归一化建立 conditional probability

**主题**：Conditional probability、Sample space、Renormalisation、Probability axioms、条件概率、样本空间

**做法**：先把注意范围限制到已发生的事件 B，保留其中的相对 probability weights，再把总概率重新缩放为 1，最后写出比值定义。

1. 给出原始 sample space 和 probability law
2. 宣布 B 已发生
3. 排除 B 外的结果
4. 保留 B 内相对权重
5. 重新归一化
6. 写比值并检查条件

**学生卡点**：

知道 conditional probability 的分式，却不明白分母为什么改变，或者将 conditioning 一律理解成等概率删格子。

**原创例子**：

从标有 1 到 6 的六张牌中等概率抽一张。令 \(B=\{2,4,6\}\)、\(A=\{4,5,6\}\)。已知 B 发生后，只考虑 B 内三张牌，其中两张属于 A：

\[
P(A\mid B)=\frac{P(A\cap B)}{P(B)}
=\frac{2/6}{3/6}=\frac23.
\]

变式把六张牌改为抽取概率不同，要求使用 probability weights，不能继续只数张数。

**检查问题**：

为什么 P(B|B)=1？为什么通常 P(A|B) 与 P(B|A) 不同？如果 B 内不同结果的概率不等，应该保留什么？

**适用与边界**：

此比值定义要求 P(B)>0；零概率条件的进一步理论不在本卡范围。MIT 开头的 countable additivity 和 probability-zero 讨论属于 Extension，不自动加入 ECON0005 Week 2 正式核心。Bayes 可作练习桥接，范围仍以 UCL slides 为准。

- 参考：[Lecture 2: Conditioning and Bayes' Rule2](https://ocw.mit.edu/courses/6-041sc-probabilistic-systems-analysis-and-applied-probability-fall-2013/resources/lecture-2-video-2/)

## TM-PROB-003 · 从自然频数与筛选过程引出 Bayes

**主题**：Bayes theorem、Prior、Likelihood、Posterior、Base rate、贝叶斯、基准率

**做法**：先让学生识别已知与所求的 conditional probabilities，再用代表性人数追踪筛选后的组成，最后把相同结构写成 prior、likelihood 和 posterior。

1. 明确要推断的事件和给定信息
2. 先预测并说出相关数据
3. 选择便于计算的虚构总体
4. 分别追踪不同组的筛选人数
5. 在筛选结果内求比例
6. 推广为 Bayes 公式并讨论 prior

**学生卡点**：

混淆 P(flag|default) 与 P(default|flag)，或忽略 base rate，只根据分类器准确性作答。

**原创例子**：

这是虚构的教学模型：1,000 笔贷款中 2% 会 default；系统标记其中的 80%，并误标另外 980 笔中的 5%。标记组中有 \(20\times0.8=16\) 笔 default，以及 \(980\times0.05=49\) 笔非 default。

\[
P(\mathrm{default}\mid\mathrm{flag})
=\frac{16}{16+49}=\frac{16}{65}\approx24.6\%.
\]

变式只改变 prior，要求先预测 posterior 怎样变化，再重算。

**检查问题**：

80% 对应哪个方向的条件概率？分母为什么需要包含 false positives？若两个组被标记的概率相同，观察 flag 是否还会改变 prior？

**适用与边界**：

人数是理想化比例模型，不代表真实贷款数据或借贷建议。需要明确两组穷尽且互斥、观察机制与 P(flag)>0。面积图需按 probability mass 绘制，不能拿任意 Venn diagram 的面积当概率。来源提及的心理实验未独立核查，不把其数值作为本项目已验证结论。

- 参考：[Bayes theorem, the geometry of changing beliefs](https://www.youtube.com/watch?v=HZGCoVF3YvM)
