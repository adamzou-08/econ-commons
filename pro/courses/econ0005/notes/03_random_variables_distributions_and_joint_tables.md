# S03 · Random variables、CDF/PMF/PDF、joint与conditional distributions

状态：浙大4e指定定义段落与表格已分析；本章原创例子独立归一化和积分核验。常见Bernoulli/Binomial/Poisson/Uniform/Exponential/Normal模型已另见S10；其余分布与非线性变换按需扩充。

## 来源

浙大4e PDF pp.49、52–54（Chapter 2 §§3–4），pp.74–75、77–79（Chapter 3 §§2–3）。大部分为OCR阅读，未将全部公式标成原图已核验。

## 1. 定义与符号

Random variable \(X:\Omega\to\mathbb R\)把outcome映射成数，并要求\(\{\omega:X(\omega)\le x\}\)是event。X是random object，x是threshold/realisation，不能混用。

**CDF** \(F_X(x)=P(X\le x)\)，所有real-valued distributions都有CDF。其nondecreasing、right-continuous，极限为0和1。对a<b：

\[
P(a<X\le b)=F_X(b)-F_X(a),\quad
P(X=x)=F_X(x)-F_X(x^-).
\]

**PMF** \(p_X(x)=P(X=x)\)用于discrete X；总和1。若distribution **absolutely continuous**，存在非负PDF f使\(F_X(x)=\int_{-\infty}^x f(t)dt\)，总积分1。PDF是density，可以>1；singleton概率仍为0。仅有continuous CDF一般不保证存在PDF，此区别作为严谨性补充，基础课程主要处理discrete与有density的情形。

## 2. 原创完整例子：density不是probability

\[
f_X(x)=\begin{cases}2x,&0<x<1,\\0,&\text{otherwise}.\end{cases}
\]

积分\(\int_0^1 2x\,dx=1\)，所以合法。CDF为0(x≤0)、x²(0<x<1)、1(x≥1)。区间\(P(1/2<X\le3/4)=9/16-1/4=5/16\)。\(f_X(3/4)=3/2>1\)并无问题；\(P(X=3/4)=0\)。

只改scale：Y=2X。\(F_Y(y)=F_X(y/2)\)，所以\(f_Y(y)=\frac12 f_X(y/2)=y/2\)，0<y<2。缺掉Jacobian factor 1/2会使积分变成2。

## 3. Joint、marginal与conditional要同时看

对discrete pair：\(p_{ij}=P(X=x_i,Y=y_j)\)，nonnegative且总和1。Marginal为按另一变量求和；conditional为只在相应行/列内renormalise。

原创表（row=X，column=Y）：

| |Y=0|Y=1|X marginal|
|---|---:|---:|---:|
|X=0|0.1|0.3|0.4|
|X=1|0.2|0.4|0.6|
|Y marginal|0.3|0.7|1|

\[
P(X=1\mid Y=1)=\frac{0.4}{0.7}=\frac47,\qquad
P(Y=1\mid X=1)=\frac{0.4}{0.6}=\frac23.
\]

两种conditional的分母不同，各自的conditional probabilities必须在被求变量上加和为1。Independence要求所有\(p_{ij}=p_{i\cdot}p_{\cdot j}\)；这里0.1≠0.4×0.3，所以不independent。不能只检查一个碰巧相等的cell。

## 4. Continuous joint与support

若joint density f_XY存在，\(f_X(x)=\int f_{XY}(x,y)dy\)，且在\(f_Y(y)>0\)的相应点可定义\(f_{X|Y}(x|y)=f_{XY}(x,y)/f_Y(y)\)，不同版本可能只a.e.定义。因为\(P(Y=y)=0\)，这个公式不能直接说成用正概率event定义相除；需density条件化的框架。

原创例：\(f_{XY}(x,y)=2\)在\(0<y<x<1\)，其他0。Support三角形面积1/2，积分1；\(f_X(x)=2x\)，\(f_Y(y)=2(1-y)\)。因此给定X=x，Y的conditional density为1/x、0<y<x。必须先画support，不能把每次积分边界都写0到1。

Variation：给定marginals能否恢复joint？一般不能。相同marginals允许不同dependence结构；只有额外independence才可乘起来。

辅助：[3Blue1Brown · Bayes theorem](https://www.3blue1brown.com/lessons/bayes-theorem)（英语，conditional的面积/比例直觉；continuous的measure细节由本文补充）。
