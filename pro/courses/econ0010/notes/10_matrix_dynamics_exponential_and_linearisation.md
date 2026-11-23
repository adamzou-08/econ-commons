# M10 · Matrix dynamics、matrix exponential与linearisation

状态：AMET指定段落已分析；matrix exponential和系统解由本项目重推。原书部分公式的求和号、matrix/vector次序需纠正，不能照抄。

## 来源

AMET PDF pp.51–52（§2.11）、95–96（§4.3）、103–104（§4.4）；p.52、95原图已核对。。只覆盖这些段落，不表示2/4章或其所有例题已完成。

## 1. Matrix recurrence的一般式不需inverse

固定column vectors，\(\mathbf x_{t+1}=B\mathbf x_t+\mathbf b\)。逐次展开/induction给

\[
\mathbf x_t=B^t\mathbf x_0+\sum_{j=0}^{t-1}B^j\mathbf b.
\]

这对任意square B、constant b成立；t=0的sum为空。只有当I−B invertible时才可改写

\[
\mathbf x^*=(I-B)^{-1}\mathbf b,\qquad
\mathbf x_t=\mathbf x^*+B^t(\mathbf x_0-\mathbf x^*).
\]

证明fixed point满足\((I-B)x^*=b\)，减去它后deviation只乘B。若I−B singular，先查linear-system consistency；fixed point可能无解或不唯一。

若原方程写\(\Delta\mathbf x_t=A\mathbf x_t+\mathbf b\)，则B=I+A，stationary\(\mathbf x^*=-A^{-1}\mathbf b\)（A invertible）。所有matrix factors必须放在column b左侧；\(A^{-1}\mathbf b(B^t-I)\)通常维度不合法。AMET p.95此写法原图已核对，本文重新按列向量推导。

## 2. Discrete stability与eigenvalues

对finite-dimensional fixed B，所有initial deviations趋0 iff spectral radius \(\rho(B)<1\)。Diagonalizable时由\(B^t=PD^tP^{-1}\)直接看出；一般情形需Jordan blocks，幂中的polynomial factors乘\(|\lambda|^t\)仍在|λ|<1时趋0。若|λ|=1，是否bounded需看Jordan结构，不能按严格稳定定理下结论。

\(\Delta x=Ax+b\)对应条件\(|1+\lambda_j(A)|<1\)，而不是只看\(\lambda_j(A)<0\)；complex roots同样按modulus检查。

## 3. Matrix exponential的定义与条件

\[
e^{At}=\sum_{k=0}^{\infty}\frac{(At)^k}{k!}.
\]

任意finite square A都收敛：submultiplicative matrix norm下各项norm之和≤\(e^{|t|\|A\|}\)。在bounded time interval可逐项微分，得到\(d e^{At}/dt=Ae^{At}\)、\(e^{A0}=I\)。所以\(\dot x=Ax\)的solution为\(e^{At}x_0\)。

Diagonalizable时\(e^{At}=P\operatorname{diag}(e^{\lambda_jt})P^{-1}\)；real symmetric时才可用同一套orthonormal right eigenvectors的outer products。一般nonnormal A不能直接写\(\sum e^{\lambda_i}\mathbf v_i\mathbf v_i^T\)。

\(\det(e^{At})=e^{t\operatorname{tr}A}\)。用Jordan/triangular form可见其diagonal exponentials相乘；不是相加。AMET p.52中间一行误用了sum，最终identity则正确。对matrix log、\(\log\det A=\operatorname{tr}\log A\)需domain和branch约定；本库只在positive-definite symmetric A取real principal log时直接使用，不推广为任意real matrix都可取log。

## 4. Affine ODE的完整解

\[
\dot x=Ax+b\Rightarrow
x(t)=e^{At}x_0+\int_0^t e^{A(t-s)}b\,ds.
\]

由differentiate验证initial condition与ODE；不需A inverse。A invertible时令x*=−A⁻¹b，改写\(x(t)=x^*+e^{At}(x_0-x^*)\)。所有initial deviations趋0 iff全部eigenvalues real parts<0；这里不是modulus<1。

## 5. 原创例子：同一A在两种时间模型表现不同

\[
A=\begin{pmatrix}-1&1\\0&-2\end{pmatrix},\quad b=\begin{pmatrix}1\\2\end{pmatrix}.
\]

解Ax*+b=0得x*=(2,1)ᵀ。连续模型

\[
e^{At}=\begin{pmatrix}e^{-t}&e^{-t}-e^{-2t}\\0&e^{-2t}\end{pmatrix}.
\]

核验t=0为I；differentiate后等于A乘此matrix，两个eigenvalues−1、−2给asymptotic stability。

若改成unit-step difference \(\Delta x=Ax+b\)，B=I+A=\(\begin{pmatrix}0&1\\0&-1\end{pmatrix}\)，有eigenvalue−1，通常deviation不会趋0。Euler h=1/2时B=I+A/2，eigenvalues1/2、0，则stable。

## 6. Nonlinear linearisation及结论边界

C¹ autonomous ODE\(\dot x=F(x)\)，fixed pointp满足F(p)=0。对h=x−p：\(\dot h=J_F(p)h+o(\|h\|)\)。列向量约定\((J_F)_{ij}=\partial F_i/\partial x_j\)。若每个eigenvalue real part<0，则p locally asymptotically stable；存在positive real part则unstable。零real part时linearisation通常不能决定。

Discrete update x_next=G(x)则用J_G的modulus；若写\(\Delta x=F(x)\)，update Jacobian是I+J_F。非linear系统的exact solution一般不等于linearised exponential；近似的有效范围和time horizon另需控制。

反例：\(\dot x=-x^3\)与\(\dot x=x^3\)在0的Jacobian均为0，前者stable、后者unstable，说明borderline cases必须保留未决。
