# M03 · Determinant、eigenvalues 与 matrix powers

状态：指定原文已分析；典型原创例子已手算核验。Spectral theorem的一般证明尚未在本章完整展开。

## 来源

Frank Week 2 PDF pp.43–49、53–55；原图p.49、53、55已核对；p.49、55的源文件笔误见QA记录。另参见已研读的本地《矩阵高次幂，5个经典思路》PDF pp.1–5（）。

## 1. 定义、条件与逻辑

对square matrix，determinant是带方向的体积缩放因子。2×2时

\[
\det\begin{pmatrix}a&b\\c&d\end{pmatrix}=ad-bc.
\]

普通面积/体积用\(|\det A|\)，而不是可能为负的det。行交换变号；某行乘c使det乘c；给一行加另一行倍数不改det。对任一行i的Laplace expansion为

\[
\det A=\sum_{j=1}^n a_{ij}C_{ij},\quad
C_{ij}=(-1)^{i+j}\det A_{\widehat i\widehat j}.
\]

Minor不含符号，cofactor含符号。Adjugate是cofactor matrix的transpose。来自cofactor expansion的恒等式

\[
A\operatorname{adj}(A)=(\det A)I
\]

给出\(A^{-1}=\operatorname{adj}(A)/\det A\)，条件\(\det A\ne0\)。非对角元素之所以为0，是因为对应一份有两行相同的determinant。

**Eigenpair**要求\(A\mathbf v=\lambda\mathbf v\)且\(\mathbf v\ne0\)。因此\((A-\lambda I)\mathbf v=0\)有非零解，等价于\(\det(A-\lambda I)=0\)。不是先假定这个系统无解。

Eigenvalues按algebraic multiplicity计数；n阶characteristic polynomial在\(\mathbb C\)有n个根，不一定n个不同实根。\(\operatorname{tr}A=\sum_j\lambda_j\)，\(\det A=\prod_j\lambda_j\)。这些关系不要求diagonalizable；用eigenbasis计算幂则需要。

## 2. 从eigenvectors到matrix powers

若有n个线性无关eigenvectors，令其作为P的columns，则

\[
AP=PD\Rightarrow A=PDP^{-1}\Rightarrow A^k=PD^kP^{-1}.
\]

最后一步靠相邻\(P^{-1}P=I\)消去。Repeated eigenvalue不保证有足够eigenvectors。实对称A可选orthogonal Q，使\(A=QDQ^T\)。这是spectral theorem；本章使用该定理，未把一组2×2例子当成一般证明。

## 3. 原创完整例子：同一个矩阵三种核验

\[
A=\begin{pmatrix}2&1\\1&2\end{pmatrix},\quad
\det(A-\lambda I)=(2-\lambda)^2-1=(\lambda-1)(\lambda-3).
\]

Eigenvectors分别取\((1,-1)^T\)和\((1,1)^T\)，归一化后

\[
Q=\frac1{\sqrt2}\begin{pmatrix}1&1\\-1&1\end{pmatrix},\quad
D=\begin{pmatrix}1&0\\0&3\end{pmatrix}.
\]

检查\(Q^TQ=I\)、\(AQ=QD\)，故

\[
A^k=\frac12\begin{pmatrix}1+3^k&3^k-1\\3^k-1&1+3^k\end{pmatrix}.
\]

k=0得I；k=1得A；k=2得\(\begin{pmatrix}5&4\\4&5\end{pmatrix}\)，与直接乘法相符。Trace4=1+3、det3=1×3。

## 4. 应试变式：不能diagonalize时怎么办

\[
B=\begin{pmatrix}3&1\\0&3\end{pmatrix}=3I+N,\quad
N=\begin{pmatrix}0&1\\0&0\end{pmatrix},\quad N^2=0.
\]

只有一条独立eigendirection，不能硬造P。因I和N commute，binomial expansion终止：对k≥1，\(B^k=3^kI+k3^{k-1}N\)。k=0另为I。

Rank-one变式：\(R=\mathbf u\mathbf v^T\)，则\(R^2=(\mathbf v^T\mathbf u)R\)，从induction得\(R^k=(\mathbf v^T\mathbf u)^{k-1}R\)，k≥1。若trace=0，k≥2结果为0；k=1仍是R，避免用\(0^0\)掩盖边界。

## 5. 方法选择与常见错

先看diagonal/triangular、rank one、\(cI+N\)、block structure，再考虑characteristic polynomial。Sarrus只用于3×3，不能扩到4×4。逆与幂的公式需要对应条件；“determinant等于eigenvalues之和”错误，和对应trace。

辅助：[3Blue1Brown · Determinant](https://www.3blue1brown.com/lessons/determinant)、[Eigenvalues](https://www.3blue1brown.com/lessons/eigenvalues)（英语，观察面积、方向与不改变方向的向量）。
