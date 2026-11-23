# S08 · Method of moments、likelihood、MLE与boundary solutions

状态：浙大4e选定正文已读，PDF pp.163–165原页已检查；典型推导独立重建。此为参数估计参考单元；是否属于UCL当周考核，须再按当年slides确定。

## 来源

浙大4e Chapter 7 §1、§3，PDF pp.159–165、168–170（印刷pp.149–155、158–160）。没有研读§2的完整censoring推导；p.168只读所列例子结尾及估计量标准，不能把它计作整节已学。

## 1. 新概念：从哪种模型估计哪个parameter

参数模型\(\{p_\theta:\theta\in\Theta\}\)先指定possible distributions与parameter space。固定observed sample x后，**likelihood**是θ的函数\(L(\theta;x)\)。iid discrete样本用\(\prod_i p_\theta(x_i)\)，有density的iid样本用\(\prod_i f_\theta(x_i)\)。有dependence时不能直接乘marginal densities，应使用正确joint model。

Likelihood不是θ的probability distribution，通常不对θ积分为1。Continuous情形的density也不是observed point的正概率；它通过小邻域的相对density比较或相同dominating measure来定义likelihood。

**MLE**是\(\hat\theta\in\arg\max_{\theta\in\Theta}L(\theta;x)\)，可能不唯一、不存在或位于boundary。Log-likelihood \(\ell=\log L\)在L>0时保留ordering，但不能删掉parameter-dependent support。Score equation\(\ell'(\theta)=0\)仅找differentiable interior candidates；还要检查boundaries与global optimality。

## 2. Method of moments：方程、识别与条件

若需估k个parameters，可尝试将k个population moments\(m_j(\theta)=E_\theta X^j\)与sample moments\(\hat m_j=n^{-1}\sum_iX_i^j\)相等。必须确认moments存在、方程可识别、解位于parameter space；不是“k个方程必定唯一解”。

例如Uniform[a,b]且a<b：\(EX=(a+b)/2\)，\(\operatorname{Var}X=(b-a)^2/12\)。令\(A_1=\bar X,A_2=n^{-1}\sum X_i^2\)，得

\[
\hat a_{MM}=A_1-\sqrt{3(A_2-A_1^2)},\quad
\hat b_{MM}=A_1+\sqrt{3(A_2-A_1^2)}.
\]

这里使用分母n的second central moment，不是直接替换成分母n−1的S²。Finite-sample moment estimate未必包含所有observed extrema；不能混同MLE的support约束。

## 3. Bernoulli MLE完整推导与boundary variation

iid Bernoulli(p)，p∈[0,1]，sample success count K。\(L(p)=p^K(1-p)^{n-K}\)。当0<K<n，在0<p<1：

\[
\ell'(p)=\frac Kp-\frac{n-K}{1-p}=0\Rightarrow\hat p=K/n,
\quad
\ell''(p)=-\frac K{p^2}-\frac{n-K}{(1-p)^2}<0.
\]

两端likelihood为0，故为unique global max。若K=0，L=(1−p)ⁿ单调下降，max在p=0；若K=n，max在p=1。此时score equation不会给一个合法interior解。

如果模型改为p∈(0,1)，all-success/all-failure样本只有supremum，没有attained MLE。变化来自parameter space，不是“忘了求导公式”。

## 4. Normal MLE：为什么variance除n

iid Normal(μ,σ²)，μ∈R、σ²>0。令s=σ²：

\[
\ell(\mu,s)=-\frac n2\log(2\pi)-\frac n2\log s
-\frac1{2s}\sum_i(x_i-\mu)^2.
\]

对μ的FOC给\(\hat\mu=\bar x\)；等价地，\(\sum_i(x_i-\mu)^2=\sum_i(x_i-\bar x)^2+n(\mu-\bar x)^2\)使μ=mean全局最优。

令SSE=\(\sum_i(x_i-\bar x)^2>0\)，profile log-likelihood对s求导：

\[
\ell_p'(s)=-\frac n{2s}+\frac{SSE}{2s^2}
=\frac{SSE-ns}{2s^2}.
\]

在s<SSE/n时正、大于时负，所以\(\hat\sigma^2_{ML}=SSE/n\)为global max。Unbiased S²=SSE/(n−1)优化的是另一性质；MLE不自动unbiased。

若SSE=0，在s→0⁺时likelihood无界，没有上述σ²>0空间内的finite MLE。不要把0填作合法positive variance而略去这个条件。

原创算例：observations 2、4、6，mean4、SSE8；ML variance8/3，unbiased sample variance4。两个答案在不同问题下都可正确。

## 5. Uniform MLE：最优点恰好在support boundary

原书p.165例6：Uniform[a,b]，采用density \(1/(b-a)\)在a≤x≤b。若observed min m、max M且m<M，则

\[
L(a,b)=(b-a)^{-n}\mathbf1\{a\le m,\ b\ge M\}.
\]

要maximise便在保持覆盖全部observations的前提下最小化width，因此\(\hat a=m,\hat b=M\)。在内部求\(\partial_a\ell=0,\partial_b\ell=0\)找不到答案，因为最优在allowed support boundary。若m=M，width可趋0，须另行处理不存在finite MLE的退化情况。

原创单参数variation：Uniform[0,θ]、θ>0、observed max M>0。\(L=\theta^{-n}\mathbf1\{\theta\ge M\}\)，故\(\hat\theta_{ML}=M\)，MM estimate为2mean。Data(0.05,0.05,0.90)时MLE=0.90，MM=2/3；后者并不覆盖最大observation。进一步\(E[M]=n\theta/(n+1)\)（由\(F_M(m)=(m/\theta)^n\)积分），所以MLE biased，但它仍consistent：\(P(M\le\theta-\varepsilon)=(1-\varepsilon/\theta)^n\to0\)。Unbiased与consistent不能混用。

本例explicitly采用含端点的density版本。参数相关support的边界值、parameter space是否open，都应写清；不能用“continuous变量点概率0”忽略likelihood的support条件。

## 6. Estimator评估与适用边界

Bias、variance、MSE与consistency分别记录。比如任意n都只用X₁估μ可能unbiased，但variance不随n减小，通常不consistent；sample mean在iid有限均值条件下consistent。

MLE的consistency/asymptotic normality不是无条件保证；本节没有证明一般regularity theory。Censored data、weighted/non-iid sampling与misspecification须另建likelihood，不能直接套iid公式。

## 7. 与数学课相互帮助

本节统一应用M05/M07的方法：先写domain与support→求interior candidates→检查边界→证global max→用反例检验省略条件。它说明“求导设0”是工具步骤，不能代替整个优化问题。
