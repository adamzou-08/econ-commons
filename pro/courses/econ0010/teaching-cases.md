# 教学案例 · ECON0010

每个案例写明适用的学生卡点、讲解顺序、原创例子和使用边界。

## TM-LA-001 · 从 basis vectors 的去向引出 matrix multiplication

**主题**：Linear transformation、Basis vectors、Matrix-vector multiplication、线性变换、矩阵乘法

**做法**：先明确 transformation 的输入和输出，再让学生用两个 basis vectors 的像重建任意输入的像，最后把结果写成矩阵乘法。

1. 说明 vector → vector 的函数
2. 给出两个 basis vectors 的像
3. 让学生分解一个新向量
4. 保留相同系数组合变换后的向量
5. 将两个像按列写入 matrix
6. 连接到逐行计算并作变式

**学生卡点**：

会套 matrix multiplication 规则，但不明白为什么这样乘、为什么 columns 有特殊含义。

**原创例子**：

设线性变换满足

\[
T(\mathbf e_1)=\begin{pmatrix}2\\1\end{pmatrix},\qquad
T(\mathbf e_2)=\begin{pmatrix}-1\\3\end{pmatrix}.
\]

先由学生写出 \(\mathbf v=2\mathbf e_1+\mathbf e_2\)，再得到

\[
T(\mathbf v)=2T(\mathbf e_1)+T(\mathbf e_2)
=\begin{pmatrix}3\\5\end{pmatrix},\qquad
A=\begin{pmatrix}2&-1\\1&3\end{pmatrix}.
\]

最后用 \(A\begin{pmatrix}2\\1\end{pmatrix}\) 核对，说明两种计算表达同一变换。

**检查问题**：

给出新的 basis vectors 的像时，能否不背逐项规则，求出一个新向量的像？如果换成非线性函数，这个重建步骤为什么可能失效？

**适用与边界**：

可用于 Week 2 matrix 与 functions 的连接。正式定义使用 additivity 和 homogeneity；图形中的直线、网格和原点是辅助理解，不能用一次画图代替一般性证明。

- 参考：[Linear transformations and matrices | Chapter 3, Essence of linear algebra](https://www.youtube.com/watch?v=kYB8IZa5AuE)

## TM-LA-002 · 用输入是否可恢复连接 inverse、column space 与 null space

**主题**：Inverse matrix、Linear systems、Column space、Null space、Singular matrix、逆矩阵、线性方程组

**做法**：将 Ax=b 解释为寻找产生输出 b 的输入，分别提问输出是否可到达、可到达时输入是否唯一，再引出 inverse 和信息丢失。

1. 把方程写成输入输出问题
2. 先看可逆变换如何恢复输入
3. 构造两个不同输入产生同一输出
4. 比较一个可到达输出与一个不可到达输出
5. 以 column space 和 null space 命名观察到的结构
6. 回到方程求解与核验

**学生卡点**：

把 inverse 理解成逐个元素取倒数，或认为 singular 一定表示方程没有解。

**原创例子**：

取

\[
A=\begin{pmatrix}1&2\\2&4\end{pmatrix}.
\]

对 \(\mathbf b_1=\begin{pmatrix}3\\6\end{pmatrix}\)，方程化为 \(x_1+2x_2=3\)，有无穷多组解。对 \(\mathbf b_2=\begin{pmatrix}3\\7\end{pmatrix}\)，两个方程冲突，没有解。

再观察

\[
A\begin{pmatrix}-2\\1\end{pmatrix}=\begin{pmatrix}0\\0\end{pmatrix}.
\]

沿这个非零方向改变输入不会改变输出，因此无法从输出唯一恢复输入。

**检查问题**：

保持同一个 singular matrix，只改变右端向量，为什么解的存在性可能改变？若已有一个解，怎样利用 null space 得到另一个解？

**适用与边界**：

先在 square matrices 上讨论通常意义的 inverse。Rank、column space 与 null space 若超出本周 slides，标为 Extension；不要将 square 情形的等价条件直接推广到任意 rectangular matrix。

- 参考：[Inverse matrices, column space and null space | Chapter 7, Essence of linear algebra](https://www.youtube.com/watch?v=uQhTuRlWMxw)

## TM-LA-003 · 先说明 elimination 目标，再用失败情形设计变式

**主题**：Gaussian elimination、Pivot、Row exchange、Augmented matrix、消元、主元

**做法**：每次 row operation 先指出要消去哪一个 entry，再计算 multiplier；紧接着问当前 pivot position 为零时能否补救，区分算法暂时受阻和方程结构的问题。

1. 明确本步要消去的项
2. 由目标反求 multiplier
3. 在 augmented matrix 上同步操作右端
4. 检查 pivot 与 back substitution
5. 改变一个关键条件
6. 辨别可换行补救和无唯一解

**学生卡点**：

机械做 row operations，不理解 multiplier；看到对角位置为零就断言 singular；只改左侧而漏改右端。

**原创例子**：

先给出

\[
\left(\begin{array}{cc|c}0&1&1\\1&2&3\end{array}\right).
\]

左上角为零，但交换两行即可继续，得到 \(x_2=1\)、\(x_1=1\)。这不是 singular 的充分证据。

变式改为 \(x_1+2x_2=5\)、\(2x_1+4x_2=11\)。第二行减去第一行的两倍产生 \(0=1\)，说明无解；把 11 改为 10，则得到冗余方程，需要继续讨论自由变量。

**检查问题**：

Pivot position 为零是否必然无唯一解？一次 row operation 为什么必须同步改变右端？怎样区分 0=0 与 0=1？

**适用与边界**：

适合应试版 standard method → variation。若用 pivots 求 determinant，需计入 row exchange 和 row scaling 的影响；不能无条件把任意消元所得对角元直接相乘。只在讨论 square system 时把少于 n 个 pivots 与非可逆联系。

- 参考：[Lecture 2: Elimination with matrices](https://ocw.mit.edu/courses/18-06-linear-algebra-spring-2010/resources/lecture-2-elimination-with-matrices/)

## TM-CALC-001 · 通过逐项匹配导数自己构造 Taylor polynomial

**主题**：Taylor polynomial、Taylor series、Local approximation、Coefficient、泰勒展开、局部近似

**做法**：先提出用简单 polynomial 替代难处理函数的需求，再逐项匹配函数值和 derivatives，让每个 coefficient 解决一个明确问题。

1. 说明近似要解决什么问题
2. 选 base point 和 polynomial 阶数
3. 匹配 value
4. 匹配 first derivative
5. 匹配 second derivative并解释 factorial
6. 比较近处与远处并讨论误差

**学生卡点**：

能抄 Taylor 公式，但不理解 factorial、展开中心以及 polynomial 与 infinite series 的区别。

**原创例子**：

在 0 附近近似 \(f(x)=\ln(1+x)\)，设 \(p_2(x)=c_0+c_1x+c_2x^2\)。匹配条件依次给出

\[
p_2(0)=f(0)=0,\qquad p_2'(0)=f'(0)=1,\qquad
p_2''(0)=f''(0)=-1.
\]

因此 \(c_0=0\)、\(c_1=1\)、\(2c_2=-1\)，得到

\[
\ln(1+x)\approx x-\frac{x^2}{2}\quad\text{在 }x=0\text{ 附近}.
\]

近似式使用 \(\approx\)，匹配点处的条件使用 \(=\)。

**检查问题**：

为什么 c₂ 不是直接等于 f″(0)？若把展开中心改成 a，为什么使用 (x−a) 的幂？有限阶近似和 infinite series 等于函数分别需要检查什么？

**适用与边界**：

函数值、斜率、二阶变化的匹配先解释清楚，再引入一般公式。不能不加条件地声称加项必然在任意位置提高精度，或存在各阶 derivatives 就保证等于 Taylor series。Week 2 中仅在 slides 支持时作为核心，否则标为 optimisation 桥接或 Extension。

- 参考：[Taylor series | Chapter 11, Essence of calculus](https://www.youtube.com/watch?v=3d6DsjIBzJ4)

## TM-CALC-002 · 从 derivative 的极限逐步得到 linear approximation

**主题**：Derivative、Difference quotient、Linear approximation、Remainder、导数、线性近似

**做法**：固定 base point，逐步区分 finite difference quotient 和其极限；从比值近似到函数增量，再得到局部线性模型。

1. 固定 base point 与 displacement
2. 写出 difference quotient
3. 说明取极限才得到 derivative
4. 改写为有限小步长的近似
5. 乘回 displacement
6. 写函数值近似并讨论 remainder

**学生卡点**：

把有限差商直接等同于 derivative，或在改写公式时不清楚固定量、变化量及误差。

**原创例子**：

取 \(f(x)=\sqrt{x}\)、base point \(a=9\)，有 \(f'(9)=1/6\)。因此对充分小的 h，

\[
f(9+h)=3+\frac{h}{6}+o(|h|).
\]

代入 \(h=0.12\) 得到近似 \(\sqrt{9.12}\approx3.02\)。让学生分别指出 base point、位移、线性预测与未直接算出的误差。

**检查问题**：

为什么有限 h 下不能直接把差商写成 f′(9)？如果需要确定误差不超过某个数，还需要什么信息？

**适用与边界**：

需要在 base point differentiable；预测是局部近似，有限 h 的精度需进一步误差控制。将这一思路迁移到多元时，要明确 derivative 是 linear map，不能仅靠 partial derivatives 存在保证 differentiability。

- 参考：[Clip 3: Linear Approximation and the Definition of the Derivative](https://ocw.mit.edu/courses/18-01sc-single-variable-calculus-fall-2010/resources/clip-3-linear-approximation-and-the-definition-of-the-derivative/)

## TM-CALC-003 · 用路径参数连接 directional derivative 与 gradient

**主题**：Directional derivative、Gradient、Linear map、Unit vector、Chain rule、方向导数、梯度

**做法**：从已知的坐标轴方向变化率出发，写出任意直线方向的参数化，再区分每单位距离变化率和随时间变化率，连接 derivative linear map 的 gradient 表示。

1. 固定 base point
2. 说明 displacement 与 direction 的区别
3. 写 h=t u
4. 将路径代入函数
5. 用 linear approximation 或 chain rule 求变化率
6. 检查 unit vector 与速度
7. 解释 gradient 的 Euclidean 向量表示

**学生卡点**：

看懂 linear approximation 后，仍不知道为什么 gradient 可以与 direction vector 相联系；把方向与速度混为一谈。

**原创例子**：

令 \(f(x,y)=x^2+3y\)，在 \(\mathbf p=\begin{pmatrix}1\\2\end{pmatrix}\) 处，

\[
\nabla f(\mathbf p)=\begin{pmatrix}2\\3\end{pmatrix},\qquad
\mathbf u=\begin{pmatrix}3/5\\4/5\end{pmatrix},\qquad
D_{\mathbf u}f(\mathbf p)=\nabla f(\mathbf p)\cdot\mathbf u=\frac{18}{5}.
\]

若改为路径 \(\mathbf r(t)=\mathbf p+t\begin{pmatrix}3\\4\end{pmatrix}\)，在 t=0 的随时间变化率为 18；路径速度为 5，因此每单位距离变化率仍为 \(18/5\)。

**检查问题**：

把方向向量放大五倍时，随参数的变化率怎样改变？为什么 unit direction 的归一化能区分方向与速度？L(u) 和 gradient 各是什么类型的对象？

**适用与边界**：

在 base point differentiable 时 derivative linear map 可写为 L(h)=∇f(p)·h，使用标准 Euclidean inner product。Unit vector 用于每单位距离变化率；仅有 partial derivatives 存在不充分。Gradient 非零时才有唯一 steepest-ascent unit direction；若为零，各方向一阶变化率均为零。若非本周核心，作为先修桥接。

- 参考：[Session 38 Clip: Directional Derivatives](https://ocw.mit.edu/courses/18-02sc-multivariable-calculus-fall-2010/resources/clip-directional-derivatives/)
