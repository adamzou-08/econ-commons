# S04 · Expectation、variance、covariance与best linear prediction

状态：浙大4e指定段落已分析；本章原创例子手算并以独立恒等式核验。Sample OLS、causal interpretation另列，不能与population projection混同。

## 来源

浙大4e PDF pp.110–113、116–117（印刷pp.100–103、106–107），Chapter 4。OCR漏掉平方与补集，定义以下列正式推导为准，原页视觉核验范围另记。

## 1. 定义、存在性和单位

若\(E|X|<\infty\)，expectation为discrete sum \(\sum_xxp_X(x)\)或density integral \(\int xf_X(x)dx\)。\(E[g(X)]\)可直接对g(X)积分/求和，不必先求其分布。Linearity不要求independence，但相应expectations应有定义。

若\(E[X^2]<\infty\)：

\[
\operatorname{Var}(X)=E[(X-\mu)^2]=E[X^2]-\mu^2,\quad \mu=E[X].
\]

从展开平方、取expectation得到第二式。SD为variance的平方根，单位与X相同；variance单位是X单位的平方。

\[
\operatorname{Cov}(X,Y)=E[(X-EX)(Y-EY)]=E[XY]-EX\,EY.
\]

有限二阶矩保证cross-moment可积。若两边variance正，correlation为\(\rho=\operatorname{Cov}(X,Y)/(\sigma_X\sigma_Y)\)。零variance时correlation未定义，不应填0。

## 2. 重要公式的完整来源

\[
\operatorname{Var}(aX+bY)=a^2\operatorname{Var}(X)+b^2\operatorname{Var}(Y)+2ab\operatorname{Cov}(X,Y).
\]

因为中心化后为\(a(X-EX)+b(Y-EY)\)，展开平方并取expectation。独立且二阶矩有限⇒covariance0；反过来不成立。

对random vector，\(\Sigma=E[(\mathbf X-E\mathbf X)(\mathbf X-E\mathbf X)^T]\)，任意v有\(v^T\Sigma v=\operatorname{Var}(v^T\mathbf X)\ge0\)，所以covariance matrix positive semidefinite。这直接连接ECON0010的quadratic forms。

## 3. 原创反例：uncorrelated但dependent

X uniform于−1、0、1，Y=X²。\(EX=0,EY=2/3,E[XY]=E[X^3]=0\)，所以covariance0；\(\operatorname{Var}X=2/3\)，\(\operatorname{Var}Y=2/9\)，correlation0。可是\(P(Y=0\mid X=0)=1\ne P(Y=0)=1/3\)，明显dependent。

独立核验variance：Y为Bernoulli(2/3)，variance=(2/3)(1/3)=2/9，与moment subtraction一致。不能把零线性关联误说成没有任何关系。

## 4. Best linear prediction完整推导

给定finite second moments且\(\operatorname{Var}X>0\)，选a,b最小化\(L(a,b)=E[(Y-a-bX)^2]\)。这是population projection objective。

先对a求FOC：\(E[Y-a-bX]=0\)，得\(a=EY-bEX\)。代入并中心化：

\[
L=\operatorname{Var}Y-2b\operatorname{Cov}(X,Y)+b^2\operatorname{Var}X.
\]

因此唯一\(b^*=\operatorname{Cov}(X,Y)/\operatorname{Var}X\)，\(a^*=EY-b^*EX\)。这是正系数quadratic最小值；若两variance正，最小loss为\(\operatorname{Var}Y(1-\rho^2)\)，非负性同时给\(|\rho|\le1\)。

对上节X、Y例子，b*=0，a*=2/3。Linear predictor不能看出U型关系，但Y确由X完全决定；预测类别被限制为linear正是原因。

## 5. 易错、variation与econometrics边界

- \(E[XY]=EX\,EY\)不能无条件使用；\(E[X/Y]\)更不能直接分成ratio。
- 独立样本均值variance=σ²/n；有dependence时必须保留covariance terms。
- Projection residual与X uncorrelated，不自动推出independent、causal effect或\(E[\varepsilon|X]=0\)。
- VarX=0时b无法由公式唯一识别；不要除以0。

Sample OLS用有限样本loss替代population expectation，其存在性、rank与inference条件须另行建立。该教材本节不是对任何economic regression给出causal解释的授权。

辅助：[3Blue1Brown · Dot products](https://www.youtube.com/watch?v=LyGKycYT2v0)（英语，projection几何；随机变量inner product为本节扩展，不宣称视频直接讲此回归模型）。
