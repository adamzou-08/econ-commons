# M07 · Constrained optimisation：从可行方向推导Lagrange与SOC

状态：本节整合既有同济选段、方法卡和原创核验；AMET对应原文尚未整节复核，未按AMET给出逐题答案。当前2026/27 Moodle对应Term 1 Week 4。

## 来源与范围

同济下册7e PDF pp.123–128的Lagrange段落已重新读取（并非每页逐式视觉核验）。AMET目录把constrained optimisation放于3.5–3.7，PDF p.3；该目录目前只作后续研读定位。下面推导为本项目独立重建，不声称整段来自同济或AMET原文。

## 1. 问题、定义与regularity

\[
\max_{\mathbf x\in U} f(\mathbf x)\quad\text{subject to }g(\mathbf x)=c,
\]

U open，f,g在候选点附近C²。假设\(\nabla g(\mathbf x^*)\ne0\)（单个equality constraint的regularity）；可行曲线\(\gamma(t)\)穿过该点，其velocity \(\mathbf v=\gamma'(0)\)满足

\[
0=(g\circ\gamma)'(0)=\nabla g(\mathbf x^*)^T\mathbf v.
\]

这些v构成tangent space。目标在regular constrained interior optimum沿所有tangent directions一阶变化为0，故gradient f在normal direction：

\[
\nabla f(\mathbf x^*)=\lambda\nabla g(\mathbf x^*).
\]

定义\(\mathcal L=f-\lambda(g-c)\)，FOC为\(\nabla_x\mathcal L=0, g=c\)。多约束时需要constraint Jacobian满row rank，不能只检查每个gradient分别非零。

## 2. 为什么SOC用Lagrangian Hessian

沿可行曲线二次求导约束：

\[
\nabla g^T\gamma''(0)+\mathbf v^TH_g\mathbf v=0.
\]

对目标同样求导并代入FOC：

\[
(f\circ\gamma)''(0)=\mathbf v^TH_f\mathbf v+\nabla f^T\gamma''(0)
=\mathbf v^T(H_f-\lambda H_g)\mathbf v.
\]

故只在tangent space检查\(H_{xx}\mathcal L\)。Local max的必要条件是非正，若在每个非零tangent direction严格负则是充分条件（regular C² equality manifold）。不能用全空间的H_f定号，也不能仅看全空间H_L是否负定。

## 3. 原创完整例子：凸目标也能有constrained maximum

\[
f(x,y)=x^2+y^2,\qquad g(x,y)=x^2+2y^2=1.
\]

FOC：\(2x=2\lambda x,\;2y=4\lambda y\)。若x≠0，则λ=1；若y≠0，则λ=1/2，所以两者不能同时非零。加约束得candidates \((\pm1,0)\)、\((0,\pm1/\sqrt2)\)。

在(1,0)：gradient g=(2,0)，tangent v=(0,a)。λ=1时\(H_L=\operatorname{diag}(0,-2)\)，故\(v^TH_Lv=-2a^2<0\)，是strict local maximum。其他三点按同法分类。

独立全局核验：约束给\(x^2+y^2=1-y^2\in[1/2,1]\)，所以±1,0为global maxima，0,±1/√2为global minima。原H_f=2I正定，不会阻止约束集上的maximum。

## 4. 三种方法的联系与失效条件

- **Substitution**：能解出一个变量时将其代入，得到沿可行集的一元问题，须保留domain和各分支。
- **Implicit differentiation / slope equality**：局部\(g_y\ne0\)时，\(y'=-g_x/g_y\)，令\(d f(x,y(x))/dx=0\)，与Lagrange FOC一致。分母为零处须改参数。
- **Lagrange**：避免显式解约束，使用tangent/normal结构；regularity失败时FOC可能漏掉真最优点。

反例：constraint \(g(x,y)=x^2+y^2=0\)只含原点，任何目标在该可行集上都取最值；若目标f=x，原点\(\nabla g=0\)而\(\nabla f\ne0\)，不存在所需λ。这不否定真实极值，而是regularity不成立。

Inequality constraints、boundary和KKT另开章节；本节不把equality FOC冒充其完整方法。

辅助：[一高数 · Lagrange multipliers](https://www.bilibili.com/video/BV1e9GQzHEhK)（中文，关注消元与分类），[3Blue1Brown · Gradient descent](https://www.3blue1brown.com/lessons/gradient-descent)（英语，仅gradient直觉；不是本节SOC证明）。
