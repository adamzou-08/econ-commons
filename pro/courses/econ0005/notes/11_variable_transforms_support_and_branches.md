# S11 · Variable transforms：support、inverse branches 与 atoms

状态：浙大4e Chapter 2 §5指定原页PDF pp.61–64（印刷pp.51–54）已核对；线性变换、square和sine例题重新推导。并未将该节所有延伸题或全书标为完成。

来源：`概率论与数理统计_第四版.pdf`。下列多分支一般式与mixed-distribution反例为项目补充。前置：S03 · CDF/PDF、S10 · 常见模型。

## 1. 最稳妥的起点：先把event写出来

已知X，定义 \(Y=g(X)\)。对measurable g，总有

\[
F_Y(y)=P(g(X)\le y).
\]

这一步不需要g一一对应，也不要求Y有PDF。任务是把 \(g(X)\le y\) 改写成X所在的区间或区间并集，再用X的分布计算。

顺序：**X的support → Y的range → 解不等式 → 分段CDF → 检查是否有jumps → 能求density的部分再求导。**

常见误解是把density当成函数值直接“代进去”：\(f_Y(y)\)通常不是 \(f_X(g(y))\)。需要找原来的哪些x被映射到y，并计算长度尺度如何改变。

## 2. Monotone变换：inverse derivative为何出现

先假设X absolutely continuous，g在相关support区间C¹、strictly monotone，且g′不为0；inverse记h。

若g increasing，在Y的range内部：

\[
F_Y(y)=P(X\le h(y))=F_X(h(y)),\quad
f_Y(y)=f_X(h(y))h'(y).
\]

若g decreasing，不等号反向：

\[
F_Y(y)=P(X\ge h(y))=1-F_X(h(y)),\quad
f_Y(y)=-f_X(h(y))h'(y).
\]

这里用到X没有point mass。合并两种情况，a.e.有

\[
f_Y(y)=f_X(h(y))\,|h'(y)|,
\]

range之外为0。这个absolute value让density保持非负；support的转换与derivative factor同样重要。

**长度直觉：** y附近的一小段dy，对应原来x附近的一段约 \(|h'(y)|dy\)。同一块probability被放进新的横轴长度，density必须相应缩放。这与ECON0010的chain rule相连，而不是新增一条无理由的背诵公式。

### 原书例2，PDF p.61

\[
f_X(x)=\frac{x}{8},\quad0<x<4;\qquad Y=2X+8.
\]

Y的range为(8,16)，h(y)=(y−8)/2，h′=1/2。故

\[
f_Y(y)=\frac{(y-8)/2}{8}\cdot\frac12
=\frac{y-8}{32},\quad8<y<16.
\]

归一化检查：\(\int_8^{16}(y-8)/32\,dy=1\)。若漏掉1/2，积分会变成2。

### 原创变式：Y=8−2X

range改为(0,8)，inverse derivative为−1/2，density用其absolute value：

\[
f_Y(y)=\frac{8-y}{32},\quad0<y<8.
\]

也可直接算 \(F_Y(y)=1-F_X((8-y)/2)=1-(8-y)^2/64\)，0<y<8。于是 \(P(Y\le4)=3/4\)，可以与density积分相互核对。

## 3. Many-to-one：不能漏掉另一条inverse branch

原书例3令 \(Y=X^2\)，X有density。Y≥0；对y>0：

\[
F_Y(y)=P(-\sqrt y\le X\le\sqrt y)
=F_X(\sqrt y)-F_X(-\sqrt y).
\]

求导时，第二项既有前面的负号，也有inverse branch导数的负号，最终相加：

\[
f_Y(y)=\frac{f_X(\sqrt y)+f_X(-\sqrt y)}{2\sqrt y},\quad y>0.
\]

只有当某个root在X的support外，才能把对应项当作0；不能不看support就永远乘2，也不能永远只留正root。

对standard Normal X，两侧density相等：

\[
f_Y(y)=\frac{e^{-y/2}}{\sqrt{2\pi y}},\quad y>0,
\]

即 \(\chi^2_1\)。在y→0⁺时density趋于∞并不表示0处有positive mass；\(P(Y=0)=P(X=0)=0\)，且该singularity可积。用CDF核验 \(P(Y\le1)=2\Phi(1)-1\approx0.6826895\)。

一般地，若g有有限个分段C¹的monotone branches、每段导数非零且没有额外atoms，则对regular value y，

\[
f_Y(y)=\sum_{x_i:\,g(x_i)=y}\frac{f_X(x_i)}{|g'(x_i)|}.
\]

这不是不带条件的“万能公式”：critical values、flat pieces、atoms都需要另查。

## 4. 原书sine例子：相同公式，不同input support

PDF pp.63–64，A>0、\(\Theta\sim\operatorname{Uniform}(-\pi/2,\pi/2)\)，\(V=A\sin\Theta\)。在这个角度区间，sin是strictly increasing，inverse为 \(h(v)=\arcsin(v/A)\)，

\[
h'(v)=\frac1{\sqrt{A^2-v^2}},\qquad
f_V(v)=\frac1{\pi\sqrt{A^2-v^2}},\quad -A<v<A.
\]

Normalization：arcsin(v/A)从−π/2变到π/2，总增量π，除以π得到1。

原书p.64随后要求思考 \(\Theta\sim\operatorname{Uniform}(0,\pi)\)。此时sin先增后减，V的range是(0,A)。对0<v<A，event由两个角度区间组成：

\[
F_V(v)=\frac{2\arcsin(v/A)}\pi,
\quad
f_V(v)=\frac2{\pi\sqrt{A^2-v^2}}.
\]

这是本项目对该延伸题的独立解答，没有把它冒充书中已给出的解析。若沿用第一问的density又只取positive support，积分只剩1/2。

例如A=2，后一模型中 \(P(V\le1)=1/3\)；前一signed模型中则为2/3。function g没变，input distribution/support变了，output distribution就会变。

## 5. Continuous X的函数可以有atom

原书p.62脚注明确提醒，continuous X的函数不一定仍是continuous random variable。

原创例：\(X\sim\operatorname{Uniform}(-1,1)\)，\(Y=\max(0,X)\)。所有negative x都被压到同一个值0，因此

\[
P(Y=0)=\frac12,
\qquad
F_Y(y)=\begin{cases}
0,&y<0,\\
(y+1)/2,&0\le y<1,\\
1,&y\ge1.
\end{cases}
\]

CDF在0处jump=1/2，其余(0,1)上的continuous part density为1/2，总积分也只有1/2。另一个1/2存于atom；**不存在一个对Lebesgue measure的普通PDF能单独表示整个distribution**。若仅对CDF在非jump点求导，再强行归一化为1，会改变原模型。

这是有用的economic联系：存在floor、censoring或zero outcome的模型，可能同时出现point mass和continuous part。这里仅说明这种机制，不把它当成已完成相应econometric estimator的推导。

## 6. 方法检查与辅助视频

- 写出Y的range之后，density是否在range之外为0？
- g′<0时是否翻转inequality，并用absolute inverse derivative？
- 同一个y是否有多于一个有效root？
- density积分不足1，是漏了branch，还是distribution有atom？
- 归一化、CDF endpoints与单个interval probability能否互相验证？

辅助：[Harvard Stat 110 · Lecture 14: Standardization, Normal and LOTUS](https://www.youtube.com/watch?v=9vp1Ll2NpRw)，用于linear standardization与随机变量函数的背景；不是本章nonlinear branches的逐题讲解。沿用既有官方目录匹配链接，本轮未完整观看。Expectation可直接用LOTUS计算，并不总需要先求整个Y的distribution，见S04。
