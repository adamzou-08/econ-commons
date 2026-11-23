# M09 · First-order difference/ODE：stationary state与stability

状态：AMET §4.2选段PDF pp.88–92已读，pp.89–92原图已核对；原例4.3的finite-sum上界有源文件笔误。不是Chapter 4全章完成。

## 来源、版本与domain

AMET v2.0 April 27 2026，PDF pp.88–92（印刷pp.87–91）。此书自述解释2025/26并保留旧内容，当前教学顺序仍由2026/27 Moodle决定。Discrete t取nonnegative integers；continuous t取real time，不能直接混用derivatives和increments。

## 1. 核心定义

**Difference equation** \(y_{t+1}=r y_t+b\)描述一步update。**Stationary state / fixed point** y*满足\(y^*=ry^*+b\)。**Asymptotic state**是某条solution的limit，若存在；不是每个fixed point自动吸引附近paths。

r≠1时y*=b/(1−r)。令deviation \(z_t=y_t-y^*\)，则\(z_{t+1}=r z_t\)，induction得

\[
y_t=y^*+r^t(y_0-y^*).
\]

也可逐次展开为\(r^t y_0+b\sum_{k=0}^{t-1}r^k\)。t=0是empty sum=0；注意上界t−1。

## 2. Stability的全部parameter cases

- |r|<1：任意初值都收敛到y*；0<r<1单调趋近（由初值在哪侧定方向），−1<r<0交替趋近。
- |r|>1：非零deviation放大；若初值恰为y*，仍永远停在y*。不能说每个initial condition都发散。
- r=−1：deviation交替等幅，通常two-cycle，不asymptotically stable。
- r=1、b≠0：\(y_t=y_0+bt\)，无fixed point；b=0时每个initial value都为fixed point，通常没有共同attractor。
- r=0：一步到b，此后不变。

若写成\(y_{t+1}-y_t=a y_t+b\)，则r=1+a，stable条件是−2<a<0；a≠0时fixed point=−b/a。若constant term改成−b，fixed point改为+b/a，必须跟着方程符号走。

## 3. 原教材例4.3独立推导与source核验

AMET PDF p.90：\(5y_{t+1}+4y_t=5\)，y₀=1。故r=−4/5、b=1，y*=5/9：

\[
y_t=\frac59+\frac49\left(-\frac45\right)^t.
\]

直接核验t=0得1，t=1得1/5；代入\(5y_{t+1}+4y_t\)后两个exponential terms抵消，常数为5。|r|<1所以limit=5/9。

原图某一sum的上界印为n且从0开始，与下一行closed form及初值不一致；正确是0到t−1。原图的stationary value是5/9，native extraction把分式次序破坏成类似“9.5”，这项是提取错误，不能指称原书stationary calculation错误。

## 4. ODE与time-step的正确联系

\[
\dot y=a y+b.
\]

a≠0时y*=−b/a，deviation满足\(\dot z=az\)，积分/分离得

\[
y(t)=y^*+e^{at}(y(0)-y^*).
\]

a<0时asymptotically stable，a>0时非零deviation放大；a=0时y(t)=y(0)+bt。不能将continuous稳定条件a<0直接用于unit-step difference equation。

Euler step h>0为\(y_{t+h}-y_t=h(ay_t+b)\)，而不是改time label却遗漏右侧h。对a<0，数值update稳定需\(|1+ha|<1\)，即0<h<−2/a；continuous ODE稳定也可能被过大Euler step破坏。

## 5. 原创variation与经济解释

取\(\dot y=-3y+6\)，equilibrium2。Exact solution\(2+e^{-3t}(y_0-2)\)。Euler h=1的deviation multiplier−2，通常发散；h=0.2则multiplier0.4，收敛。先区分经济模型本身与离散数值算法，再讨论“系统不稳定”。

Non-autonomous f(t,y)的constant stationary solution须对所有相关t满足f(t,y*)=0；不能只在某个t解一次。Convergence of increments to0也不足以推出sequence有finite limit，例如log(t+1)的increments趋0但自身发散。

辅助视频见现有Dynamics索引；优先对应difference/ODE版本，未找到核对过的具体video时保留该检索入口。
