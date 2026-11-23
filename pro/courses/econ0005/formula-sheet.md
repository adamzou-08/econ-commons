# ECON0005 公式表

Statistics for Economics。由项目知识库的公式索引整理，共 28 条。每条写明适用条件和出处；“核验”说明这一条是怎样检查过的。和老师的 slides / notes 冲突时，以原件为准。

## S01 · Probability space、events、公理与counting

### F-S01 · Probability additivity

$$
P(\bigcup_i A_i)=\sum_iP(A_i)
$$

- **适用条件**：pairwise disjoint events; countable family
- **出处**：概率论与数理统计_第四版.pdf p.17,18
- **核验**：definition and derived finite consequences reconstructed; source OCR not authoritative
- **推导**：章节笔记 `01_probability_events_and_counting.md`

### F-S02 · Union probability

$$
P(A\cup B)=P(A)+P(B)-P(A\cap B)
$$

- **适用条件**：events on same probability space; no independence needed
- **出处**：概率论与数理统计_第四版.pdf p.19
- **核验**：independent disjoint partition proof
- **推导**：章节笔记 `01_probability_events_and_counting.md`

### F-S03 · Birthday collision

$$
1-\prod_{j=0}^{k-1}(1-j/d)
$$

- **适用条件**：iid uniform birthdays on d days; 1≤k≤d; k>d gives1
- **出处**：Week 2 预习笔记：概率入门.pdf p.4,5,7
- **核验**：exact product and three numerical values independently recomputed; original lecture table absent
- **推导**：章节笔记 `01_probability_events_and_counting.md`

## S02 · Conditional probability、Bayes与independence

### F-S04 · Bayes formula

$$
P(B_i\mid A)=P(A\mid B_i)P(B_i)/\sum_jP(A\mid B_j)P(B_j)
$$

- **适用条件**：partition B_j; positive conditioning probabilities; P(A)>0
- **出处**：概率论与数理统计_第四版.pdf p.25,28,29
- **核验**：independent derivation and textbook example recalculation; p29 original table checked
- **推导**：章节笔记 `02_conditional_probability_bayes_independence.md`

## S03 · Random variables、CDF/PMF/PDF、joint与conditional distributions

### F-S05 · CDF interval probability

$$
P(a<X\le b)=F_X(b)-F_X(a)
$$

- **适用条件**：a<b; endpoint conventions matter at atoms
- **出处**：概率论与数理统计_第四版.pdf p.49
- **核验**：difference-of-nested-events proof; OCR minus-order error not copied
- **推导**：章节笔记 `03_random_variables_distributions_and_joint_tables.md`

### F-S06 · Density and conditional density

$$
P(X\in B)=\int_B f_X;\quad f_{X|Y}=f_{XY}/f_Y
$$

- **适用条件**：absolutely continuous distributions; positive marginal density at conditioning point; versions may be a.e.
- **出处**：概率论与数理统计_第四版.pdf p.52,53,54,78
- **核验**：definition and original support-integral examples checked; no complete measure-theoretic proof
- **推导**：章节笔记 `03_random_variables_distributions_and_joint_tables.md`

## S04 · Expectation、variance、covariance与best linear prediction

### F-S07 · Variance-covariance

$$
\operatorname{Var}(aX+bY)=a^2\operatorname{Var}X+b^2\operatorname{Var}Y+2ab\operatorname{Cov}(X,Y)
$$

- **适用条件**：finite second moments
- **出处**：概率论与数理统计_第四版.pdf p.110,111,113,116,117
- **核验**：independent expansion; uncorrelated/dependent counterexample checked
- **推导**：章节笔记 `04_expectation_covariance_and_population_regression.md`

### F-S08 · Population linear projection

$$
b^*=\operatorname{Cov}(X,Y)/\operatorname{Var}X,\ a^*=EY-b^*EX
$$

- **适用条件**：finite second moments; VarX>0; prediction not causal identification
- **出处**：概率论与数理统计_第四版.pdf p.117
- **核验**：complete centered-square derivation; no claim of sample inference validity
- **推导**：章节笔记 `04_expectation_covariance_and_population_regression.md`

## S05 · LLN、CLT与sampling distributions

### F-S09 · Weak LLN finite-variance proof

$$
P(|\bar X-\mu|\ge\varepsilon)\le\sigma^2/(n\varepsilon^2)\to0
$$

- **适用条件**：iid finite variance; more general finite-mean theorem not proved here
- **出处**：概率论与数理统计_第四版.pdf p.129,130
- **核验**：independent Chebyshev proof; standard theorem scope distinguished
- **推导**：章节笔记 `05_lln_clt_and_sampling_distributions.md`

### F-S10 · iid CLT

$$
\sqrt n(\bar X-\mu)/\sigma\Rightarrow N(0,1)
$$

- **适用条件**：iid; finite nonzero variance; asymptotic distribution
- **出处**：概率论与数理统计_第四版.pdf p.131,132
- **核验**：source original p131 selected image review recorded separately; CF proof outline invokes lemmas not reproved
- **推导**：章节笔记 `05_lln_clt_and_sampling_distributions.md`

### F-S11 · Sample variance unbiasedness

$$
E S^2=\sigma^2,\ S^2=\sum_i(X_i-\bar X)^2/(n-1)
$$

- **适用条件**：iid finite variance; n≥2; does not imply S unbiased
- **出处**：概率论与数理统计_第四版.pdf p.146
- **核验**：independent centered-sum identity and expectation
- **推导**：章节笔记 `05_lln_clt_and_sampling_distributions.md`

### F-S12 · Normal mean t pivot

$$
(\bar X-\mu)/(S/\sqrt n)\sim t_{n-1}
$$

- **适用条件**：iid normal sample; unknown sigma; n≥2
- **出处**：概率论与数理统计_第四版.pdf p.173,174
- **核验**：orthogonal-normal decomposition explained; original p174 checked
- **推导**：章节笔记 `05_lln_clt_and_sampling_distributions.md`

## S06 · Point estimation、pivots与confidence intervals

### F-S13 · MSE decomposition

$$
MSE=Var(\hat\theta)+Bias(\hat\theta)^2
$$

- **适用条件**：finite second moment; fixed parameter model
- **核验**：independent complete square expansion
- **推导**：章节笔记 `06_point_estimation_and_confidence_intervals.md`

### F-S14 · Normal mean confidence interval

$$
\bar X\pm t_{n-1,1-\alpha/2}S/\sqrt n
$$

- **适用条件**：iid normal; unknown sigma; lower-CDF quantile; exact under model
- **出处**：概率论与数理统计_第四版.pdf p.173,174
- **核验**：original page and textbook sample independently checked
- **推导**：章节笔记 `06_point_estimation_and_confidence_intervals.md`

### F-S15 · Normal variance confidence interval

$$
[ (n-1)S^2/q_{1-\alpha/2},\ (n-1)S^2/q_{\alpha/2}]
$$

- **适用条件**：iid normal; q are lower-CDF chi-square(n−1) quantiles
- **出处**：概率论与数理统计_第四版.pdf p.175
- **核验**：pivot inequality inversion derived; p175 image not yet checked
- **推导**：章节笔记 `06_point_estimation_and_confidence_intervals.md`

## S07 · Hypothesis testing、p-values、power与CI联系

### F-S16 · Two-sided z p-value

$$
p=2[1-\Phi(|z|)]
$$

- **适用条件**：specified two-sided simple/boundary null normal sampling model
- **出处**：概率论与数理统计_第四版.pdf p.188,189,190
- **核验**：normal tail calculation verified; null probability is not posterior
- **推导**：章节笔记 `07_hypothesis_testing_and_decision_errors.md`

## S08 · Method of moments、likelihood、MLE与boundary solutions

### F-S17 · Likelihood and MLE

$$
L(\theta;x)=\prod_i f_\theta(x_i),\quad\hat\theta\in\arg\max_{\theta\in\Theta}L
$$

- **适用条件**：iid density model; include parameter-dependent support; existence/boundary checks required
- **出处**：概率论与数理统计_第四版.pdf p.162,163,164,165
- **核验**：selected original pages checked; Bernoulli/Normal/Uniform independently derived
- **推导**：章节笔记 `08_point_estimation_likelihood_and_boundaries.md`

### F-S18 · Normal variance MLE

$$
\hat\mu=\bar X,\quad\hat\sigma^2=\sum_i(X_i-\bar X)^2/n
$$

- **适用条件**：iid normal; sigma²>0; observed SSE>0 for finite interior scale MLE
- **出处**：概率论与数理统计_第四版.pdf p.164
- **核验**：profile likelihood derivative and source original checked
- **推导**：章节笔记 `08_point_estimation_likelihood_and_boundaries.md`

### F-S19 · Uniform endpoint estimation

$$
\hat a=X_{(1)},\quad\hat b=X_{(n)}
$$

- **适用条件**：Uniform[a,b], inclusive endpoint density convention; observed min<max; support inequalities retained
- **出处**：概率论与数理统计_第四版.pdf p.165
- **核验**：source original and width-minimization argument checked
- **推导**：章节笔记 `08_point_estimation_likelihood_and_boundaries.md`

## S10 · Distribution选择：从生成机制到公式与参数

### F-S22 · Binomial PMF and moments

$$
P(X=k)=\binom nkp^k(1-p)^{n-k};\ EX=np;\operatorname{Var}X=np(1-p)
$$

- **适用条件**：n independent Bernoulli trials, common p; k0..n; degenerate endpoint cases interpreted separately
- **出处**：概率论与数理统计_第四版.pdf p.43,44,45
- **核验**：source PMF checked; moments independently derived using indicators
- **推导**：章节笔记 `10_distribution_models_and_parameter_conventions.md`

### F-S23 · Poisson PMF and moments

$$
P(X=k)=e^{-\lambda}\lambda^k/k!;\ EX=\operatorname{Var}X=\lambda
$$

- **适用条件**：lambda>0; k nonnegative integer; lambda expected count in specified interval, not automatically rate
- **出处**：概率论与数理统计_第四版.pdf p.47,48
- **核验**：source PMF checked; shifted-sum moment proof; source example independently recomputed
- **推导**：章节笔记 `10_distribution_models_and_parameter_conventions.md`

### F-S24 · Uniform PDF and moments

$$
f(x)=\mathbf1_{(a,b)}(x)/(b-a);\ EX=(a+b)/2;\operatorname{Var}X=(b-a)^2/12
$$

- **适用条件**：a<b; fixed-parameter probability computations; density endpoint choices have probability zero
- **出处**：概率论与数理统计_第四版.pdf p.54,55
- **核验**：source PDF/CDF checked; original uniform example and project moment derivation
- **推导**：章节笔记 `10_distribution_models_and_parameter_conventions.md`

### F-S25 · Exponential rate versus scale and memorylessness

$$
f(x)=re^{-rx}\mathbf1_{x>0};\ EX=1/r;\operatorname{Var}X=1/r^2;\ P(X>s+t\mid X>s)=e^{-rt}
$$

- **适用条件**：rate r>0, scale theta=1/r; s,t>=0; model assumed exponential
- **出处**：概率论与数理统计_第四版.pdf p.55,56
- **核验**：source uses scale theta; conversion, moments and survival ratio independently derived
- **推导**：章节笔记 `10_distribution_models_and_parameter_conventions.md`

### F-S26 · Normal PDF and standardisation

$$
f(x)=\exp[-(x-\mu)^2/(2\sigma^2)]/(\sigma\sqrt{2\pi});\ Z=(X-\mu)/\sigma\sim N(0,1)
$$

- **适用条件**：X~Normal(mu,sigma²); sigma>0; standardising arbitrary X alone does not imply normality
- **出处**：概率论与数理统计_第四版.pdf p.56,57,58
- **核验**：source PDF/standardisation checked; Gaussian polar integral and moments reconstructed
- **推导**：章节笔记 `10_distribution_models_and_parameter_conventions.md`

### F-S27 · Hypergeometric contrast to Binomial

$$
P(X=k)=\binom Kk\binom{N-K}{n-k}/\binom Nn
$$

- **适用条件**：uniform sample of n items without replacement;0<=K<=N,0<=n<=N; feasible support max(0,n−N+K)..min(n,K)
- **出处**：概率论与数理统计_第四版.pdf p.44,45
- **核验**：project counting derivation; cited source pages motivate dependence/approximation, not attributed as original displayed formula
- **推导**：章节笔记 `10_distribution_models_and_parameter_conventions.md`

## S11 · Variable transforms：support、inverse branches 与 atoms

### F-S28 · Monotone density transformation

$$
f_Y(y)=f_X(h(y))|h\prime(y)|,\quad h=g^{-1}
$$

- **适用条件**：X absolutely continuous; g C1 strictly monotone with nonzero derivative on support interval; y in transformed range, a.e.
- **出处**：概率论与数理统计_第四版.pdf p.61,62,63
- **核验**：original theorem viewed; increasing/decreasing CDF proof rederived
- **推导**：章节笔记 `11_variable_transforms_support_and_branches.md`

### F-S29 · Finite inverse branch sum

$$
f_Y(y)=\sum_{x_i:g(x_i)=y}f_X(x_i)/|g\prime(x_i)|
$$

- **适用条件**：finite piecewise C1 monotone branches; nonzero derivatives on branches; regular y; no unaccounted flat-piece atoms; a.e.
- **出处**：概率论与数理统计_第四版.pdf p.61,63,64
- **核验**：CDF branch derivation and sine extension normalization
- **推导**：章节笔记 `11_variable_transforms_support_and_branches.md`

### F-S30 · Squared variable density

$$
f_{X^2}(y)=[f_X(\sqrt y)+f_X(-\sqrt y)]/(2\sqrt y),\quad y>0
$$

- **适用条件**：X absolutely continuous; roots outside support contribute0; density value at0 arbitrary, no atom there
- **出处**：概率论与数理统计_第四版.pdf p.61,62
- **核验**：original formula and two-root CDF derivative checked
- **推导**：章节笔记 `11_variable_transforms_support_and_branches.md`
