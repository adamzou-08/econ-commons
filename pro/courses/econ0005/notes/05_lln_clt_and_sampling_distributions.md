# S05 · LLN、CLT与sampling distributions

状态：浙大4e指定段落已分析；WLLN的finite-variance证明及sample variance推导独立重建。CLT使用明确列出的定理，不声称完成一般CLT的完整基础证明。

## 来源

浙大4e Chapter 5 PDF pp.129–133（印刷pp.119–123），Chapter 6 PDF pp.138–141、145–146（印刷pp.128–131、135–136）。本章normal sampling的正交分解是项目补充推导；未声称原书这些页完整证明了它。

## 1. 新对象与需要说清的假设

Random sample \(X_1,\dots,X_n\)是random variables；sample realisation \(x_1,\dots,x_n\)是观察之后的数字。**Statistic**是样本的已知函数，不含unknown parameter，例如\(\bar X\)和\(S^2\)。Sampling distribution是反复抽样下statistic的distribution，不是“样本里数据点的histogram”。

**iid**同时要求identically distributed与mutually independent。有限总体不放回sample一般不independent；从同一人/同一班级反复测量也不能因数量多就当iid。教材举例里的抽样假设需要对实际数据重新判断。

## 2. Sample mean与WLLN的独立推导

若iid且\(EX_i=\mu\)、\(\operatorname{Var}X_i=\sigma^2<\infty\)，则

\[
E\bar X=\mu,\qquad \operatorname{Var}\bar X=\frac1{n^2}\sum_i\sigma^2=\frac{\sigma^2}{n}.
\]

由Chebyshev：对任意ε>0，

\[
P(|\bar X-\mu|\ge\varepsilon)\le\frac{\sigma^2}{n\varepsilon^2}\to0.
\]

这证明finite-variance条件下的weak LLN：\(\bar X\xrightarrow p\mu\)。浙大陈述的iid有限均值版更广；这里的证明只覆盖额外有限variance的情形，不能把证明范围写大。Convergence in probability不表示每一个样本路径的误差单调减小。

## 3. CLT说的究竟是哪一个量

iid、finite \(0<\sigma^2<\infty\)时，

\[
Z_n=\frac{\sqrt n(\bar X-\mu)}\sigma
=\frac{\sum_iX_i-n\mu}{\sigma\sqrt n}\xrightarrow d N(0,1).
\]

所以大样本时\(\bar X\)近似\(N(\mu,\sigma^2/n)\)，不是说每个X_i变normal。原始sum的variance是nσ²，mean的variance是σ²/n，standardisation不能交换。

证明结构（扩展，明确使用lemma）：对standardised Y，finite second moment给characteristic function \(\phi_Y(t)=1-t^2/2+o(t^2)\)。iid给\(\phi_{Z_n}(t)=[\phi_Y(t/\sqrt n)]^n\to e^{-t^2/2}\)。再用Lévy continuity theorem推出distribution convergence。这里没有独立证明CF expansion lemma与Lévy theorem，不能称完整自足的一般证明。

没有“n≥30永远可靠”的定理；tail、skewness与dependence会影响近似。无有限variance时本版CLT不适用；iid本身不能保证一切。

## 4. 为什么sample variance除n−1

\[
\sum_i(X_i-\bar X)^2=\sum_i(X_i-\mu)^2-n(\bar X-\mu)^2.
\]

取expectation得\(n\sigma^2-n\cdot\sigma^2/n=(n-1)\sigma^2\)，因此

\[
S^2=\frac1{n-1}\sum_i(X_i-\bar X)^2
\]

在iid finite-variance模型下unbiased。\(S=\sqrt{S^2}\)本身一般不是σ的unbiased estimator。\(S/\sqrt n\)估计mean的SE，与sample SD S不同。

## 5. Normal sample的exact distributions与条件

若iid\(N(\mu,\sigma^2)\)：\(\bar X\)exact normal；\((n-1)S^2/\sigma^2\sim\chi^2_{n-1}\)，且\(\bar X\)与\(S^2\)independent。可把standard normal sample vector按\(\mathbf1/\sqrt n\)及其orthogonal complement分解；normal joint density在orthogonal rotation下保持独立standard normal coordinates。第一坐标给mean，其他n−1个坐标平方和给residual sum of squares。这说明degrees of freedom和independence的来源。

于是n≥2时

\[
T=\frac{\bar X-\mu}{S/\sqrt n}\sim t_{n-1}.
\]

Unknown σ导致分母也random，不能把它当成constant z denominator。非normal总体的t近似需要额外asymptotic论证，不是这个exact theorem。

## 6. 原创例子和variation

iid Bernoulli(p) sample：mean是sample proportion；expectation p，variance p(1−p)/n。对n=100、p=0.2，SD(\(\bar X\))=0.04；单个X的SD=0.4，相差√n=10倍。

Chebyshev给\(P(|\bar X-p|\ge0.1)\le0.16\)，是bound；CLT给双侧近似\(2[1-\Phi(2.5)]\)，是approximation。不能把较精确外观的近似当严格bound。

Variation：若100个observations全部等于同一个Bernoulli draw，\(\bar X=X_1\)，variance仍0.16，不随n缩小。重复记录同一信息不等于增加100个independent observations。

辅助：[3Blue1Brown · Central limit theorem](https://www.youtube.com/watch?v=zeJD6dqJ5lo)（英语，现有视频库VR-STAT-001；整集可选看）。
