# S06 · Point estimation、pivots与confidence intervals

状态：已分析浙大interval estimation指定页；normal mean CI及原教材例子独立核验。MLE与method of moments整节尚未研读，本章不冒充已完成其覆盖。

## 来源与版本

浙大4e Chapter 7 §§4–5，PDF pp.171–175（印刷pp.161–165）。原教材quantile用upper-tail记法；本文统一为lower-CDF quantile \(q_p=F^{-1}(p)\)，避免把两个尾概率的记号混套。

## 1. Estimator、estimate与误差

Estimator \(\hat\theta=T(X_1,\dots,X_n)\)是random variable；estimate \(T(x_1,\dots,x_n)\)是数。Bias为\(E_\theta\hat\theta-\theta\)，若二阶矩存在，

\[
\operatorname{MSE}_\theta(\hat\theta)=\operatorname{Var}_\theta(\hat\theta)+\operatorname{Bias}_\theta(\hat\theta)^2.
\]

证明是\(\hat\theta-\theta=(\hat\theta-E\hat\theta)+(E\hat\theta-\theta)\)，展开平方，cross term expectation为0。Unbiased不是“每次刚好等于真值”，也不自动保证比所有biased estimators更小MSE。

## 2. Confidence procedure的定义

随机端点L(X)、U(X)满足对每个θ

\[
P_\theta\{L(X)\le\theta\le U(X)\}\ge1-\alpha.
\]

θ在frequentist模型中fixed，random的是sample和区间。Observed interval的“95%”描述这个procedure的coverage，不是自动得到\(P(\theta\in[l,u]\mid\text{data})=.95\)的posterior probability。Bayesian credible interval需要另给prior/model。

**Pivot** \(W(X,\theta)\)的distribution不依赖unknown parameters；它可包含θ，所以不是必须为statistic。先找其概率区间，再对θ解不等式。

## 3. Normal mean CI完整推导与选择

若iid normal且σ已知，\(Z=(\bar X-\mu)/(\sigma/\sqrt n)\sim N(0,1)\)。设z_p为lower-CDF quantile，

\[
P\{-z_{1-\alpha/2}\le Z\le z_{1-\alpha/2}\}=1-\alpha
\]

等价于

\[
\mu\in\left[\bar X-z_{1-\alpha/2}\frac\sigma{\sqrt n},\;
\bar X+z_{1-\alpha/2}\frac\sigma{\sqrt n}\right].
\]

若σ unknown、n≥2并维持iid normal，使用exact t pivot：

\[
\bar X\pm t_{n-1,\,1-\alpha/2}\frac S{\sqrt n}.
\]

不能因为n小就机械“用t”，也不能因为n大就无视σ是否已知。Model先决定exact/asymptotic，参数状态决定denominator和reference distribution。

## 4. 原教材例1：p.174的16袋重量

原数据为506、508、499、503、504、510、497、512、514、505、493、496、506、502、509、496 g，教材假定approximately normal。独立计算：n=16，\(\bar x=503.75\)，\(\sum_i(x_i-\bar x)^2=577\)，因此\(s^2=577/15\)，\(s\approx6.20215\)，\(SE\approx1.55054\)。

采用原页给出的critical value \(t_{15,.975}\approx2.1315\)，margin≈3.3050，CI≈[500.445,507.055] g，按一位小数为[500.4,507.1]，与原书结论一致。其有效性以sampling/normal model为条件；数据本身不能证明iid normal。

OCR在公式中把s识别成6.3022等不同数值；原页图像与独立sum-of-squares须共同核查，不能复制OCR数字。

## 5. Variance CI与不等式翻转

Normal iid、ν=n−1时，\(Q=\nu S^2/\sigma^2\sim\chi^2_\nu\)。以lower-CDF quantiles写

\[
P\{q_{\alpha/2}\le Q\le q_{1-\alpha/2}\}=1-\alpha
\Rightarrow
\sigma^2\in\left[\frac{\nu S^2}{q_{1-\alpha/2}},\frac{\nu S^2}{q_{\alpha/2}}\right].
\]

较大的quantile在lower bound的分母。注意σ²区间与σ区间要通过单调平方根变换，不能混写单位。

## 6. 原创variation与自检

给出summary n=16、mean8、sample SD2。Unknown σ的95% t interval为\(8\pm2.1315\cdot0.5\approx[6.93425,9.06575]\)。若改成known σ=2，normal z interval为\(8\pm1.959964\cdot0.5\approx[7.020018,8.979982]\)。只改“2是sample SD还是known population SD”，答案即不同。

检查：SE不是S；confidence level提高一般使本类区间变宽；同模型下n乘4使SE约减半；区间覆盖的是parameter，不是95%的individual data。

辅助视频从现有视频索引中按Confidence interval选择；尚未核实具体合适影片时不临时杜撰链接。
