# M05 · Taylor、Hessian、quadratic forms 与 unconstrained optimisation

状态：指定课件段落分析完成；关键定义原图与反例已核验；不是所有source exercises均已解答。

## 来源与记号

Frank Week 2 PDF pp.29–32、49–55；p.52–53原图已核对。另用同济下册7e pp.110–139的既有选段研究，以及一本考研线代教材的既有研究。Source IDs分别见MASTER_INDEX。所有vectors用columns；H为scalar objective的Hessian，A为quadratic form系数矩阵，二者可能差一个2。

## 1. 定义与定理的条件

若f在p附近C²，Hessian \(H_f(p)=(\partial_i\partial_j f(p))_{ij}\)为symmetric。令\(\phi(t)=f(p+t\mathbf h)\)，chain rule给出

\[
\phi'(0)=\nabla f(p)^T\mathbf h,\qquad
\phi''(0)=\mathbf h^TH_f(p)\mathbf h.
\]

从一元Taylor得到

\[
f(p+\mathbf h)=f(p)+\nabla f(p)^T\mathbf h+
\frac12\mathbf h^TH_f(p)\mathbf h+o(\|\mathbf h\|^2).
\]

二维的二阶项为\(\frac12(f_{xx}h^2+2f_{xy}hk+f_{yy}k^2)\)。2来自两个mixed terms；不能只在最后矩阵式补一个常数。若需三阶误差界，另外假设三阶导数有适当界，不从C²自动得到\(O(\|h\|^3)\)。

任意常矩阵A满足

\[
q(\mathbf x)=\mathbf x^TA\mathbf x
=\mathbf x^T\frac{A+A^T}{2}\mathbf x,\quad
\nabla q=(A+A^T)\mathbf x.
\]

只有A symmetric时才写\(\nabla q=2A\mathbf x\)，且\(H_q=2A\)。

## 2. “matrix的正负”究竟指什么

对real symmetric A：positive definite表示\(\mathbf h^TA\mathbf h>0\)对所有\(\mathbf h\ne0\)成立；negative definite为<0。Semidefinite用非严格不等号并包含零方向。Indefinite表示在不同方向取正、负。

必须排除零向量：\(0^TA0=0\)不可能>0。Frank p.52的定义行遗漏此条件；本库已修正。

用orthogonal eigenbasis，\(\mathbf h=Q\mathbf z\)，则\(\mathbf h^TA\mathbf h=\sum_i\lambda_i z_i^2\)，因此positive/negative definite分别等价所有eigenvalues正/负。非对称矩阵应先取symmetric part；不能直接用其一般eigenvalues判断quadratic form符号。

二维\(A=\begin{pmatrix}a&b\\b&c\end{pmatrix}\)：positive definite iff \(a>0,ac-b^2>0\)；negative definite iff \(a<0,ac-b^2>0\)；det<0时indefinite。det=0未决，不能直接判极值。

## 3. Necessary与sufficient conditions分开

在open domain的interior local optimum，differentiability给\(\nabla f=0\)。若C²，local min要求H positive semidefinite，local max要求negative semidefinite。这些是necessary，未必严格definite。

相反，stationary point的H positive definite足以推出strict local min；negative definite足以推出strict local max；indefinite推出saddle。证明：若\(\lambda_{\min}>0\)，二阶项≥\(\lambda_{\min}\|h\|^2/2\)，而remainder为\(o(\|h\|^2)\)，足够小的h时不能改变正号。负定同理；不定沿正、负eigendirections比较。

Frank p.53由“local maximum”直接要求negative definite的表述过强。反例：\(f(x,y)=-x^4-y^4\)在0为strict global maximum，但H(0)=0。同一个零Hessian也可能对应\(x^4+y^4\)的minimum或\(x^4-y^4\)的saddle；二阶法未决时必须看更高阶/路径。

## 4. 原创完整优化例子与答案核验

\[
f(\mathbf x)=\mathbf a^T\mathbf x-\frac12\mathbf x^TB\mathbf x,\quad
B=\begin{pmatrix}2&1\\1&2\end{pmatrix},\quad
\mathbf a=\begin{pmatrix}3\\0\end{pmatrix}.
\]

B symmetric且eigenvalues1、3>0。FOC为\(\mathbf a-B\mathbf x=0\)，用\(B^{-1}=\frac13\begin{pmatrix}2&-1\\-1&2\end{pmatrix}\)得\(\mathbf x^*=(2,-1)^T\)。

独立回代：\(B\mathbf x^*=(3,0)^T\)。Hessian为−B，negative definite。因此local max。进一步配方得到全局核验：

\[
f(\mathbf x)=f(\mathbf x^*)-
\frac12(\mathbf x-\mathbf x^*)^TB(\mathbf x-\mathbf x^*),\quad f(\mathbf x^*)=3.
\]

所以在\(\mathbb R^2\)上唯一global max。若经济模型另要求\(x_1,x_2\ge0\)，该点不可行，必须改做boundary constrained problem，不能沿用这个答案。

## 5. Congruence与similarity的易混点

令\(A=\begin{pmatrix}2&2\\2&5\end{pmatrix}\)，则\(q=2x^2+4xy+5y^2=2(x+y)^2+3y^2\)。令\(\mathbf x=C\mathbf z\)，\(C=\begin{pmatrix}1&-1\\0&1\end{pmatrix}\)，得\(C^TAC=\operatorname{diag}(2,3)\)。这是congruence，保留inertia，却不保留每个eigenvalue；A的eigenvalues为1、6。Similarity是\(C^{-1}AC\)，保留eigenvalues。只有C orthogonal时这两个形式相同。

## 6. 考试流程与variation

定义域/可行域→算gradient→求全部stationary candidates→Hessian与条件→退化时另查→boundary/global比较→回代。仅有FOC绝不直接写“maximum”。

Variation：上例把B改成\(\operatorname{diag}(2,-1)\)，FOC仍唯一，但H indefinite，为saddle且目标无有限global maximum。再改成\(\operatorname{diag}(2,0)\)，是否有stationary point取决于a的第二分量，说明det为零需要分类。

辅助：[3Blue1Brown · Taylor series](https://www.3blue1brown.com/lessons/taylor-series)（英语，一元直觉；本章用restriction推广），[一高数 · Lagrange](https://www.bilibili.com/video/BV1e9GQzHEhK)（中文，约束优化在下一单元）。
