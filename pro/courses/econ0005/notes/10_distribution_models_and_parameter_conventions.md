# S10 · Distribution选择：从生成机制到公式与参数

状态：浙大4e指定段落已阅读；下列PMF/PDF、参数与标准化公式已对照原图，典型计算独立复算。它是跨章节的自写学习笔记，不代表整章所有例题已完成；当年UCL每周具体要求仍以正式slides为准。

## 来源与前置

`概率论与数理统计_第四版.pdf`：

- Chapter 2 §2，PDF pp.43–45（印刷pp.33–35）：Bernoulli、Binomial与independence条件。
- PDF pp.47–48（印刷pp.37–38）：Poisson、Binomial limit、例5。
- Chapter 2 §4，PDF pp.54–58（印刷pp.44–48）：Uniform、Exponential、Normal、Gaussian integral和standardization。

这些指定页的原图均已查看。下文moments、额外反例和finite-population变式为项目重推，不能据此声称教材这些页逐项写有全部推导。前置：S03 · PMF/PDF/CDF、S04 · Moments。

## 1. 先回答“X记录什么”，再选distribution

| X与生成机制 | 候选模型 | 必须检查的条件 |
|---|---|---|
| 一个event是否发生，编码0/1 | Bernoulli(p) | 只有0、1两个值，p是success probability |
| n次trial中的success数 | Binomial(n,p) | 固定n；各trial independent；同一p |
| 固定区间内的event count | Poisson(λ) | 必须有模型依据；λ是该区间expected count，不能只凭“是次数”就选 |
| 固定区间内等长度部分等可能 | Uniform(a,b) | a<b；density在区间上constant |
| 恒定hazard的非负waiting time | Exponential | 明确rate或scale；memoryless是模型性质，不是所有寿命的性质 |
| 已给Gaussian模型的measurement/shock | Normal(μ,σ²) | σ>0；“连续”“对称”均不足以推出Normal |

选错模型之后，即使代入公式无误也不能得到可靠答案。

## 2. Bernoulli → Binomial：为什么有组合数

对indicator \(I\in\{0,1\}\)，\(P(I=1)=p\)，\(P(I=0)=1-p\)，所以

\[
E[I]=p,\qquad E[I^2]=p,\qquad \operatorname{Var}(I)=p(1-p).
\]

若 \(I_1,\ldots,I_n\) independent且同为Bernoulli(p)，令 \(X=\sum I_i\)。一组指定的k个success位置，其joint probability为 \(p^k(1-p)^{n-k}\)。这类disjoint位置组合共有 \(\binom nk\) 组，故

\[
P(X=k)=\binom nkp^k(1-p)^{n-k},\quad k=0,\ldots,n.
\]

Binomial theorem给总和 \([p+(1-p)]^n=1\)。Linearity给 \(E[X]=np\)；independence使所有cross-covariances为零，故 \(\operatorname{Var}(X)=np(1-p)\)。p=0或1时单独解释为degenerate distribution，避免无意义的 \(0^0\) 代入。

**反例：** 令所有 \(I_i=Z\)，其中Z为同一个Bernoulli(p)。每个trial的marginal仍为Bernoulli(p)，但 \(X=nZ\)，只可能取0或n，variance为 \(n^2p(1-p)\)。同p并不等于independent。

### 不放回抽样：Hypergeometric对照

从N件中有K件success的有限population均匀不放回抽n件。每个n件subset等可能；要有k件success，需从K件中选k、从N−K件中选n−k，故

\[
P(X=k)=\frac{\binom Kk\binom{N-K}{n-k}}{\binom Nn},
\quad\max(0,n-N+K)\le k\le\min(n,K).
\]

这是本笔记自写的counting推导。原书p.45也明确其抽查例子是以“小样本相对大population”为由近似成Binomial，不能省略“近似”。

原创变式：N=20，K=4，n=10。至少1件success的exact probability为

\[
1-\frac{\binom{16}{10}}{\binom{20}{10}}=\frac{309}{323}\approx0.9566563.
\]

直接套Binomial(10,0.2)则得 \(1-0.8^{10}\approx0.8926258\)。这里抽了一半population，差异不能忽略。

## 3. Poisson：一个参数同时控制mean与variance

\[
P(X=k)=e^{-\lambda}\frac{\lambda^k}{k!},\quad k=0,1,\ldots,\quad\lambda>0.
\]

由exponential series，概率总和为 \(e^{-\lambda}e^\lambda=1\)。移位求和：

\[
E[X]=e^{-\lambda}\sum_{k=1}^\infty\frac{k\lambda^k}{k!}
=\lambda e^{-\lambda}\sum_{j=0}^\infty\frac{\lambda^j}{j!}=\lambda.
\]

同理 \(E[X(X-1)]=\lambda^2\)，所以

\[
\operatorname{Var}(X)=E[X(X-1)]+E[X]-E[X]^2=\lambda.
\]

这里λ是一个指定时间/空间区间的expected count；若event rate为r、区间长度为t，在homogeneous Poisson process模型中才写λ=rt。单个Poisson marginal本身并未给出任意两个区间之间的independence。

### 为什么可以近似Binomial

令 \(p_n\to0\)、\(np_n\to\lambda>0\)，固定非负整数k。把Binomial PMF改写成

\[
\frac{(np_n)^k}{k!}\prod_{j=0}^{k-1}\left(1-\frac jn\right)
(1-p_n)^n(1-p_n)^{-k}.
\]

前两部分趋于 \(\lambda^k/k!\)，最后一部分趋于1；而
\(n\log(1-p_n)=-np_n+O(np_n^2)\to-\lambda\)，所以中间的 \((1-p_n)^n\to e^{-\lambda}\)。合起来得到Poisson PMF。原书p.47给的是 \(p_n=\lambda/n\) 的特例；这里将同一论证补成一般极限形式。

这是limit与approximation，有限n时不写成两个distributions完全相等。

**原书例5，p.48：** 1000个independent chips，defect probability=0.001，求至少2个defects：

\[
P(X\ge2)=1-(0.999)^{1000}-1000(0.001)(0.999)^{999}
\approx0.26424108697.
\]

Poisson(1)近似为 \(1-e^{-1}-e^{-1}\approx0.26424111766\)。此例两者恰好极接近，七位小数相同；不能从一个例子推断所有tail probabilities都有同样误差。

## 4. Uniform：等可能的是等长度区间

\[
f_X(x)=\frac1{b-a}\mathbf1_{(a,b)}(x),\qquad
F_X(x)=\begin{cases}0,&x\le a,\\(x-a)/(b-a),&a<x<b,\\1,&x\ge b.\end{cases}
\]

对 \(a\le c<d\le b\)，\(P(c<X\le d)=(d-c)/(b-a)\)。单点probability为0；density高度不需要小于1。

令 \(U=(X-a)/(b-a)\)，则U∼Uniform(0,1)。由 \(EU=\int_0^1u\,du=1/2\)、\(EU^2=1/3\)，得到

\[
EX=\frac{a+b}{2},\qquad \operatorname{Var}(X)=\frac{(b-a)^2}{12}.
\]

原书p.55电阻例子的range为900–1100Ω，OCR多识别了零。950–1050Ω对应长度100的中间区间，probability=100/200=1/2。固定参数时density端点取值不改变probabilities；涉及参数估计的support边界另见S08。

## 5. Exponential：先说rate还是scale

本篇用 **rate** r>0：

\[
f_X(x)=re^{-rx}\mathbf1_{(0,\infty)}(x),\qquad
F_X(x)=\begin{cases}0,&x<0,\\1-e^{-rx},&x\ge0.\end{cases}
\]

原书p.55用 **scale** θ>0：\(f(x)=\theta^{-1}e^{-x/\theta}\)。两者转换为 \(r=1/\theta\)。如果X单位是minutes，θ单位是minutes，r单位是per minute；看到“Exp(参数)”必须先检查作者约定。

Integration by parts给

\[
EX=\int_0^\infty xre^{-rx}dx
=[-xe^{-rx}]_0^\infty+\int_0^\infty e^{-rx}dx=\frac1r.
\]

同理 \(EX^2=2\int_0^\infty xe^{-rx}dx=2/r^2\)，所以variance=1/r²=θ²。

Survival function为 \(S(t)=P(X>t)=e^{-rt}\)，因此对s,t≥0：

\[
P(X>s+t\mid X>s)=\frac{e^{-r(s+t)}}{e^{-rs}}=e^{-rt}=P(X>t).
\]

这才是memoryless的准确表达：已等待s之后“再等超过t”的probability与新开始时相同。不是说总waiting time与过去无关，也不是说每种寿命都memoryless。

原创题：rate为0.2/min，已经等了10 min，再等超过3 min的probability是 \(e^{-0.6}\approx0.5488116\)，不是 \(e^{-2.6}\)。

## 6. Normal：σ²不是SD，标准化也不会制造Normality

\[
X\sim N(\mu,\sigma^2),\quad
f_X(x)=\frac1{\sigma\sqrt{2\pi}}\exp\left[-\frac{(x-\mu)^2}{2\sigma^2}\right],
\quad x\in\mathbb R,\ \sigma>0.
\]

为什么归一化常数是 \(\sqrt{2\pi}\)？令 \(I=\int_{-\infty}^{\infty}e^{-z^2/2}dz\)。非负积分可用Tonelli交换次序；对二维积分改用polar coordinates：

\[
I^2=\iint_{\mathbb R^2}e^{-(x^2+y^2)/2}dxdy
=\int_0^{2\pi}\int_0^\infty e^{-r^2/2}r\,dr\,d\theta=2\pi.
\]

I>0，故I=√(2π)。这是原书p.56的证明路线；Jacobian r是关键，不能漏掉。

对 \(Z=(X-\mu)/\sigma\)，由CDF substitution或PDF change of variables得Z∼N(0,1)。其density记φ，CDF记Φ。Symmetry给EZ=0；由φ′(z)=−zφ(z)，

\[
EZ^2=\int z^2\phi(z)dz
=-\int z\phi'(z)dz
=[-z\phi(z)]_{-\infty}^{\infty}+\int\phi(z)dz=1.
\]

所以EX=μ、VarX=σ²，区间probability为

\[
P(c<X\le d)=\Phi\left(\frac{d-\mu}{\sigma}\right)
-\Phi\left(\frac{c-\mu}{\sigma}\right).
\]

原书p.58例：X∼N(1,4)，因此SD=2。\(P(0<X\le1.6)=\Phi(0.3)-\Phi(-0.5)\approx0.3093739\)。数值由erf独立计算；未借此宣称全部Normal table已核验。

任何有finite positive variance的X都可中心化和除以SD，使mean0、variance1；**只有原本Normal的X**才由该linear standardization保证变成standard Normal。CLT涉及样本和/均值的渐近分布，见S05。

## 7. 自检与选看视频

应能独立回答：不放回为什么有相同marginals但不independent？计数λ与rate r是什么关系？Exponential参数写2时怎样判断mean是2还是1/2？为什么Uniform的singleton概率为0却仍能取到该数？为什么把数据减mean除SD后不一定有钟形density？

- [Harvard Stat 110 · Lecture 12: PDF, variance and Uniform](https://www.youtube.com/watch?v=Tci---bVs60)：辅助区分density高度和区间probability。
- [Harvard Stat 110 · Lecture 14: Standardization and Normal](https://www.youtube.com/watch?v=9vp1Ll2NpRw)：辅助理解X与Z的转换。

以上沿用既有官方目录核对过的链接；本轮没有取得或完整观看这两集。讲义可独立学习，视频为选看。

核验结果保存在 `references/course_knowledge/mathematical_checks_20261018_distributions.json`。未覆盖Negative binomial、Gamma/Beta、完整Poisson process和后续全部题目，按实际课程需要继续补充。
