# M02 · Vectors、matrix products 与 linear systems

状态：指定来源段落已分析；inverse例题已独立回代，相关原页抽查。默认列向量。

## 来源

Frank Week 2 PDF pp.7–8、15–17、23–28、36–37。p.26–27原图已检查。。原件。不是所有Mathematica示例均已运行。

## 1. 全部本单元新对象

\(\mathbf x\in\mathbb R^n\)是column vector；\(A\in\mathbb R^{m\times n}\)表示从\(\mathbb R^n\)到\(\mathbb R^m\)的linear map。Standard basis为\(\mathbf e_j\)，满足\(\mathbf e_i^T\mathbf e_j=\delta_{ij}\)。

\[
\mathbf a^T\mathbf b=\sum_{j=1}^n a_jb_j,\qquad
\|\mathbf a\|=\sqrt{\mathbf a^T\mathbf a}.
\]

Dot product是scalar。Outer product\(\mathbf a\mathbf b^T\)是matrix，\((i,j)\)元素为\(a_i b_j\)。不能把二者混用。

**Linear independence**：\(\sum_j c_j\mathbf v_j=\mathbf0\)只允许全零系数。**Span**：所有这些linear combinations。**Basis**：线性无关且span整个空间。**Orthonormal**额外要求各向量单位长度且互相正交；linear independence本身不要求这两点。

## 2. 为什么matrix multiplication必须row-by-column

若\(B:\mathbb R^p\to\mathbb R^n\)，\(A:\mathbb R^n\to\mathbb R^m\)，则

\[
(A(B\mathbf x))_i=\sum_{k=1}^n a_{ik}\sum_{j=1}^p b_{kj}x_j
=\sum_{j=1}^p\left(\sum_{k=1}^n a_{ik}b_{kj}\right)x_j.
\]

因此\((AB)_{ij}=\sum_k a_{ik}b_{kj}\)，\(AB\in\mathbb R^{m\times p}\)。右边B先作用。Associativity来自composition；commutativity一般不成立。

\[
(AB)^T=B^TA^T,\qquad (AB)^{-1}=B^{-1}A^{-1}
\]

第二式需要A、B均为可逆square matrices，直接检查\((AB)(B^{-1}A^{-1})=I\)。

## 3. Linear systems与合法row operations

\(A\mathbf x=\mathbf b\)每一行是一条方程。对augmented matrix\([A\mid\mathbf b]\)允许：交换两行、用非零常数乘一行、将另一行的倍数加进一行。这些都是可逆操作，所以保留解集。不能只改A不改右端，也不能除以可能为零的symbolic pivot而不分类。

**Rank**是pivot数。系统consistent当且仅当

\[
\operatorname{rank}(A)=\operatorname{rank}([A\mid\mathbf b]).
\]

一致时若rank=r、unknowns数为n，解集有n−r个free parameters；r=n时唯一。Square A的determinant非零等价于对每个b都有唯一解。det=0时可能无解，也可能无穷多解。Frank pp.26、43关于“是否存在解”的过强简写不能取代rank criterion。

## 4. 原课件练习：p.26 Practice 52（本地题库）

原题给定

\[
A=\begin{pmatrix}1&\frac12\\\frac13&1\end{pmatrix},\qquad
\mathbf b=\begin{pmatrix}1\\-1\end{pmatrix}.
\]

先求\(\det A=1-\frac16=\frac56\ne0\)，故唯一解；随后

\[
A^{-1}=\frac65\begin{pmatrix}1&-\frac12\\-\frac13&1\end{pmatrix}
=\begin{pmatrix}\frac65&-\frac35\\-\frac25&\frac65\end{pmatrix},
\qquad
\mathbf x=A^{-1}\mathbf b=\begin{pmatrix}\frac95\\-\frac85\end{pmatrix}.
\]

回代核验：\(\frac95-\frac45=1\)，\(\frac35-\frac85=-1\)。再乘\(AA^{-1}=I\)独立核验inverse。答案为项目独立推导，不宣称来自教授答案。

## 5. 只改一个条件的原创variation

\[
A=\begin{pmatrix}1&2&1\\2&4&2\end{pmatrix}.
\]

若\(\mathbf b=(3,6)^T\)，第二行减2倍第一行得到全零行。令\(x_2=s,x_3=t\)，则\(x_1=3-2s-t\)。若改成\(\mathbf b=(3,7)^T\)，同一操作得到\(0=1\)，无解。两种情况A相同，说明“singular就无解”不成立。

## 6. 应试自检与经济联系

维度→row reduction/inverse条件→求解→代回原方程→解释变量是否在经济可行域内。需求/供给方程求得的价格即使代数上唯一，仍需检查非负价格与需求有效范围。

辅助：[3Blue1Brown · Matrix multiplication](https://www.3blue1brown.com/lessons/matrix-multiplication)（英语，看composition次序）。
