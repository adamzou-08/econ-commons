# S07 · Hypothesis testing、p-values、power与CI联系

状态：浙大4e Chapter 8指定页已读；本章典型z/t过程与原教材t例独立计算。尚未覆盖two-sample、χ² goodness-of-fit与所有tests。

## 来源

浙大4e PDF pp.188–194（印刷pp.178–184）。原书部分段落用“接受H₀”且据此断言参数方向；本文按evidence强度写“fail to reject”，保留这项解释差异。

## 1. 新定义与对象

Null H₀与alternative H₁是parameter space的命题；test statistic T(X)是sample函数；rejection region C是采样前定好的规则。

**Type I error**：H₀ true而reject。Level α要求\(\sup_{\theta\in\Theta_0}P_\theta(T\in C)\le\alpha\)，composite null不能只随便检查一个θ。**Power** \(\pi(\theta)=P_\theta(T\in C)\)，在alternative处越大越易detect。Type II probability为\(1-\pi(\theta)\)，依赖specific alternative；没有脱离effect size的唯一“β”。

**p-value**：在所用null sampling model下，得到至少同样反对H₀的statistic的tail probability。它不是P(H₀ true)，也不是“结论错误的概率”。Composite null的有效p-value需适当最坏情况校准，不能无条件套simple-null公式。

## 2. Known-σ normal z-test完整推导

iid normal、known σ，检验H₀:μ=μ₀ against μ≠μ₀，则H₀下

\[
Z=\frac{\bar X-\mu_0}{\sigma/\sqrt n}\sim N(0,1).
\]

取rejection region\(|Z|>z_{1-\alpha/2}\)，其null概率为α；continuous情形>与≥的边界概率相同。Observed z的双侧p-value为\(2[1-\Phi(|z|)]\)。单侧H₁:μ>μ₀则用upper tail \(1-\Phi(z)\)；方向由研究问题在看数据前指定。

Composite H₀:μ≤μ₀的right-tail test，最坏null情况是μ=μ₀，因为μ越小，跨越固定upper threshold的概率越小。这才解释为何使用边界μ₀校准。

## 3. Unknown σ的t-test与原例核验

iid normal、unknown σ、n≥2，用\(T=(\bar X-\mu_0)/(S/\sqrt n)\)，boundary null下为\(t_{n-1}\)。

原教材PDF p.194例1给16个lifetimes：159、280、101、212、224、379、179、264、222、362、168、250、149、260、485、170。独立重算mean=241.5、SD≈98.72588；检验H₀:μ≤225 against μ>225，T≈0.66852。原页给right-tail5% critical≈1.7531，所以fail to reject H₀。

结论只能写“在该model及5%level下，样本不足以支持mean>225”；不能声称已经证明μ≤225。原文较强的“认为不大于”结论在本知识库中加以限定。

## 4. 原创variation与CI duality

若取n=25、sample mean102、known σ10，双侧检验μ₀=100，则SE2、z=1，p≈0.3173，5%下fail to reject。其95% z CI为\(102\pm1.959964\cdot2\approx[98.0801,105.9199]\)，含100，与检验一致。

这个duality要求同一个model、α、双侧方法和同一tail convention；不能拿one-sided test与任意two-sided CI直接比较。不能把“没有显著差异”当equivalence：equivalence需要事先规定可忽略差异区间及相应test。

## 5. 误解、应用与待扩充

- α是长期Type I control，不是观察到reject后H₀为真的概率。
- Increasing sample size可detect很小的effect；statistical significance不自动代表economic importance。
- 多次尝试不同outcomes、sample subsets或thresholds后只报告一个p-value，会改变整体错误率；预设检验族或另行校正。这里仅记录原则，尚未把具体multiple-testing章节标为已分析。
- 对economic causal claims，还需研究design与identification；一个小p-value不能消除confounding。

本章保留未知/未验证项：样本真实收集方式、normality是否合理、正式UCL本周教学覆盖、two-sample variants。优先按当年slides补范围。
