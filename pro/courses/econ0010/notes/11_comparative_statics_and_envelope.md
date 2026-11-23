# M11 · Comparative statics、implicit function与envelope theorem

状态：AMET PDF pp.154–156指定文字已读，p.155原图已核对；正规条件、推导和原创economic例子由本项目重建。2026/27 Moodle安排对应Term 1 Week 5，不能套用AMET旧Term 2标签。

## 来源

AMET §7.1后段、§7.2，PDF pp.154–156（印刷pp.153–155）。原文简单定理缺少适用条件且在constrained例子混用“minimise L”与“maximise over λ”等说法，本库以explicit assumptions限定。

## 1. 问的是solution变化还是optimal value变化

给定parameters θ，equilibrium/FOC系统\(F(x,\theta)=0\)的solution是x*(θ)；value function为\(V(\theta)=f(x^*(\theta),\theta)\)。Comparative statics求dx*/dθ；envelope求dV/dθ。这两个derivatives通常不同。

若F为C¹且\(D_xF(x_0,\theta_0)\)invertible，implicit function theorem给邻域内唯一C¹ solution branch，并且

\[
D_\theta x^*=-[D_xF]^{-1}D_\theta F.
\]

从\(D_xF D_\theta x^*+D_\theta F=0\)直接推出；inverse条件不能省略。Local unique branch不自动表示整个domain只有一个equilibrium。

## 2. Interior unconstrained envelope的推导

假设f足够smooth、x*(θ)是可微的interior optimiser branch，且\(\nabla_xf(x^*,\theta)=0\)。对scalar θ：

\[
V'(\theta)=f_\theta(x^*,\theta)+\nabla_xf(x^*,\theta)^T x^{*\prime}(\theta)
=f_\theta(x^*,\theta).
\]

右侧是**在optimal x处求值**、对θ的partial derivative；不是把x(θ)所有dependence随意忽略。x*(θ)如何动的一阶效应被FOC消掉。Boundary/不唯一/不可微情形需要另一个适用定理，不能机械套此证明。

## 3. Equality-constrained envelope与sign convention

约束g(x,θ)=0，\(\mathcal L=f-\lambda g\)。假设存在smooth regular optimum branch和multipliers，FOC为\(\nabla_xf=\lambda\nabla_xg\)。对约束求导：\(\nabla_xg^Tx^{*\prime}+g_\theta=0\)。因此

\[
V'=f_\theta+\nabla_xf^Tx^{*\prime}
=f_\theta-\lambda g_\theta
=\mathcal L_\theta(x^*,\lambda^*,\theta).
\]

若约束写g(x)=c，则L=f−λ(g−c)，\(dV/dc=\lambda\)。若改L的正负约定，multiplier符号同时改变；经济value derivative不变。

λ是enforce constraint的multiplier；不能把L对x和λ同时无条件maximise来替代原问题。若constraint不满足，L通常随λ无界。FOC/saddle/duality结构各有条件，不等于三变量普通maximum。

## 4. 原创完整economic例子

给定0<α<1、p₁,p₂,m>0：

\[
\max_{x,y>0}\ \alpha\log x+(1-\alpha)\log y,
\quad p_1x+p_2y=m.
\]

L=utility−λ(p₁x+p₂y−m)。FOC \(\alpha/x=\lambda p_1\)、\((1-\alpha)/y=\lambda p_2\)。分别乘x,y并相加，得1=λm，因此

\[
\lambda^*=1/m,\quad x^*=\alpha m/p_1,\quad y^*=(1-\alpha)m/p_2.
\]

Objective strictly concave，linear feasible set convex，且接近两端时log utility→−∞，故这个interior candidate是唯一global optimum。

直接代入得到

\[
V=\log m+\alpha\log\alpha+(1-\alpha)\log(1-\alpha)
-\alpha\log p_1-(1-\alpha)\log p_2.
\]

独立核验：V_m=1/m=λ；envelope对p₁给\(V_{p_1}=-\lambda x^*=-\alpha/p_1\)，与直接differentiate一致。Comparative static \(\partial x^*/\partial m=\alpha/p_1\)与V_m不同，单位和含义也不同。

Multiplier的utility-per-money单位依赖utility representation；不能把ordinal utility下的数值λ当跨学生可直接比较的welfare单位。

## 5. Variation与不成立的情形

若把预算m当成fixed却对price求导，应保留constraint的price dependence；只求f_p而忽略−λg_p会误得0。

令\(V(\theta)=\max_{x\in[-1,1]}\theta x=|\theta|\)。θ=0有多个optimisers，V在0不可微，不能不问条件就输出唯一V′(0)。AMET的简写应与这种边界分开阅读。

有n个variables和n个独立equality constraints时，feasible set可能局部只有一点，仍然是有定义的optimisation问题；“约束数必须严格小于variables否则optimisation无意义”不是一般定理。真正的regularity要求是constraint gradients的rank，distinct equations不等于independent equations。
