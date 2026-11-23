# M08 · Class 1：economic functions、profit与Mathematica核验

状态：9页课件可得文字已读；p.8原图已核查；下面经济模型和概率例子独立推导。Mathematica代码尚未在实际kernel逐条运行。

## 来源

Frank Class 1 2026/27，PDF pp.1–9。原件。数学和软件各自保留核验状态；不因读了代码就称运行通过。

## 1. Utility、production与domain

Utility u表示preference ordering：u(x)>u(x′)意味着x preferred to x′；等值表示indifference。对单一非负quantity，\(u(x)=x^\alpha\)、0<α≤1均严格递增，因此对同一可行数量集合给出相同的排序。不同curvature不自动代表不同选择；ordinal utility允许strictly increasing transformation。Marginal utility的数值依赖所用representation。

Production function F的输出有实际quantity含义，不能随意作monotonic transformation而声称同一technology。\(F(x)=10x^\alpha\)在0<α<1时\(F'>0,F''<0\)，体现diminishing marginal product。边界x=0的导数可能无穷；α=0时0⁰须另定义，不能机械代入。

## 2. Profit最大化的完整推导与参数分类

假设p,c>0、0<α<1、input x≥0：

\[
\pi(x)=10p x^\alpha-cx,\qquad
\pi'(x)=10p\alpha x^{\alpha-1}-c.
\]

FOC在x>0给

\[
x^*=\left(\frac{10p\alpha}{c}\right)^{1/(1-\alpha)}.
\]

SOC：\(\pi''(x)=10p\alpha(\alpha-1)x^{\alpha-2}<0\)。又π(0)=0，π′在0右侧趋正无穷、在∞趋−c；π是strictly concave且π(x)→−∞，因此该interior candidate是唯一global max。

用FOC \(cx^*=10p\alpha(x^*)^\alpha\)回代：\(\pi(x^*)=10p(1-\alpha)(x^*)^\alpha>0\)。这是独立核验，也说明最大profit并不是直接把derivative结果当profit。

Variation：α=1时π=(10p−c)x。若10p<c，x=0最优；相等则所有x≥0同样；大于则无有限max。α=0时若domain只含x>0，π=10p−cx只有x→0⁺的supremum，未必attained；若另定义F(0)，需按该定义比较边界。

## 3. Numerical/software procedure与数学对象对应

课件讲`=`是assignment、`==`是equation/test，`:=`是delayed evaluation；函数definition的pattern argument带underscore。`D`求导，`Solve`尝试exact equations，`N`转approximate，`Integrate`symbolic integration，`NIntegrate`numerical integration。`Plot`应先由domain/asymptote/monotonicity预测，再变plot range核查。

正确的pseudo-code：记录domain与parameter assumptions→定义objective→手算derivative→解interior FOC→检查SOC及boundaries→回代→软件核验。Graph不能单凭某个有限plot range证明全局存在最值；浮点0也不能无条件证明精确singularity。

## 4. Density、expectation与原页漏项

课件p.8设\(f_\xi(\xi)=c_0\xi\)、0≤ξ≤1。Normalisation给\(1=\int_0^1 c_0\xi d\xi=c_0/2\)，故c₀=2。

Expected value必须乘被平均的quantity：

\[
E\xi=\int_0^1 \xi f_\xi(\xi)d\xi=\int_0^1 2\xi^2d\xi=\frac23.
\]

原页p.8期待值一行误复用了normalisation积分，遗漏ξ；原图已确认。p.9代码则包含ξ×P[ξ]，本库保留差异并用正确定义计算。

## 5. 原课件p.9随机方程的完整求解

\[
x^2-\xi x-\frac14=0\Rightarrow
x_\pm(\xi)=\frac{\xi\pm\sqrt{\xi^2+1}}2.
\]

在上述density 2ξ下：\(E\xi=2/3\)。令u=ξ²+1，得到

\[
E\sqrt{\xi^2+1}=\int_0^1 2\xi\sqrt{\xi^2+1}d\xi
=\frac23(2\sqrt2-1).
\]

所以

\[
Ex_+=\frac{2\sqrt2}{3},\qquad Ex_-=\frac{2-2\sqrt2}{3}.
\]

核验：\(Ex_++Ex_-=2/3=E\xi\)，符合每个realisation的root sum。不能先把ξ替换成Eξ再解方程而期待同样结果：nonlinear solution与expectation一般不commute。

Uniform-density variation：fξ=1时\(E\xi=1/2\)，\(E\sqrt{\xi^2+1}=[\sqrt2+\log(1+\sqrt2)]/2\)；因此\(Ex_\pm=[1\pm(\sqrt2+\log(1+\sqrt2))]/4\)。这两条为独立推导，非教授官方答案。

## 6. 当前缺口

还未运行Mathematica kernel、未取得全部课后Homework正文、未对p.4图例labels逐项核对。上述数学推导的确认不扩展到这些项目。
