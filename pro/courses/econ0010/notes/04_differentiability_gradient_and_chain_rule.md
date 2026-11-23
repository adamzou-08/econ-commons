# M04 · Differentiability → linear map → gradient → directional derivative

状态：已有学生学习证据与同济指定原页复核；Frank关键简化已与反例对照。全书其他章节待分析。

## 来源

- Frank Week 2 PDF pp.27–31（p.27、28、30的指定公式已核对原图；并非pp.27–31所有公式都已验证）。
- 同济下册7e PDF pp.79–80（印刷pp.72–73）及p.113（印刷p.106）原图已于先前研读检查。本章不把两侧/单侧约定混为一个。
- 学生两页笔记的已有核对。学生整理证据不等于闭卷独立掌握。

## 1. 新定义：输入是什么，输出是什么

固定\(\mathbf p\in U\subset\mathbb R^n\)，U open。Scalar-valued f在p **differentiable**，是指存在linear map \(L:\mathbb R^n\to\mathbb R\)，满足

\[
f(\mathbf p+\mathbf h)-f(\mathbf p)=L(\mathbf h)+r(\mathbf h),\qquad
\frac{r(\mathbf h)}{\|\mathbf h\|}\to0.
\]

左边是actual increment；L是differential作用于位移的准确值；r是remainder。只有附上r才是等号。\(df_{\mathbf p}\)是映射，\(df_{\mathbf p}(\mathbf h)\)是一个数。

取\(\mathbf h=t\mathbf e_i\)，除以t取极限，得\(L(\mathbf e_i)=\partial_i f(\mathbf p)\)。因任意\(\mathbf h=\sum_i h_i\mathbf e_i\)，linearity给出

\[
L(\mathbf h)=\sum_i \partial_i f(\mathbf p)h_i
=\nabla f(\mathbf p)^T\mathbf h,\quad
\nabla f=\begin{pmatrix}\partial_1f\\\vdots\\\partial_nf\end{pmatrix}.
\]

Gradient是这个linear functional在Euclidean inner product下的vector representation。对vector-valued F，derivative用Jacobian，不能直接用一个gradient vector代替。

## 2. 为什么可以把direction代进去

固定非零\(\mathbf v\)，定义path\(\gamma(t)=\mathbf p+t\mathbf v\)。代入\(\mathbf h=t\mathbf v\)：

\[
\frac{f(\mathbf p+t\mathbf v)-f(\mathbf p)}t
=L(\mathbf v)+\frac{r(t\mathbf v)}t\to L(\mathbf v).
\]

因为\(\left|r(t\mathbf v)/t\right|=(|r(t\mathbf v)|/\|t\mathbf v\|)\|\mathbf v\|\to0\)。由此

\[
D_{\mathbf v}f(\mathbf p)=\nabla f(\mathbf p)^T\mathbf v.
\]

Unit vector\(\mathbf u=\mathbf v/\|\mathbf v\|\)才表示每单位距离的变化率；沿\(2\mathbf u\)的parameter速度快2倍，结果也乘2。

同济原节使用射线的\(t\to0^+\)约定；本章双侧\(t\to0\)约定另标。Differentiable时两者均等于gradient dot product；不可微时可能不同。例如\(f(\mathbf x)=\|\mathbf x\|\)在0沿unit direction右导数1，双侧不存在。

## 3. 为什么是steepest ascent

若\(\|\mathbf u\|=1\)，Cauchy–Schwarz给出

\[
D_{\mathbf u}f\le\|\nabla f\|.
\]

当gradient非零时，最大值在\(\mathbf u=\nabla f/\|\nabla f\|\)取得；最小值为\(-\|\nabla f\|\)。Gradient是vector，最大directional derivative是scalar。Gradient为零时每个方向的一阶变化率都是0，不能再除以gradient norm，也没有唯一steepest direction。

## 4. 关键反例：partials存在仍不可微

令\(f(x,y)=x^3/(x^2+y^2)\)（非原点），\(f(0,0)=0\)。沿坐标轴得\(f_x(0)=1,f_y(0)=0\)，所以若可微，候选L必须为\(L(h,k)=h\)。沿\((t,t)\)，actual increment为t/2，remainder为−t/2；因此

\[
\frac{|r(t,t)|}{\sqrt{2t^2}}=\frac1{2\sqrt2}\not\to0.
\]

故不可微；它甚至连续，因为\(|f(x,y)|\le|x|\)。Frank p.27将“两个partials存在”称differentiable的句子过强，不能沿用为本库正式定义。通常可用充分条件：partials在p的某邻域存在并在p连续。

## 5. Chain rule与implicit derivative

若\(z=F(\mathbf g(\mathbf x))\)，条件为内外函数在对应点differentiable，则\(D(F\circ g)=DF\,Dg\)。对scalar F，\(\nabla_x z=J_g^T\nabla F\)。

原创例：\(z=F(u,x)=u^2+x\)，\(u=xy\)。固定y，\(z_x=F_u u_x+F_x=2u\,y+1=2xy^2+1\)。漏掉显式x通路就少1。

若C¹函数\(f(x,y)=c\)且\(f_y\ne0\)，implicit function theorem局部保证y(x)，并有\(y'=-f_x/f_y\)。Tangent vector\((1,y')^T\)与gradient垂直。若\(f_y=0\)，不能直接相除，可能需要改用x(y)或检查singular point。

## 6. Week 2 原题与下标核对

**Practice 56–57，PDF p.28：** 对 \(f(x,y)=xy^2+y-x\)，固定另一个变量后逐项求导：

\[
f_x=y^2-1,\qquad f_y=2xy+1,\qquad
\nabla f=\begin{pmatrix}y^2-1\\2xy+1\end{pmatrix}.
\]

**Practice 58，同页：** \(\mathbf a=(-1,1)^T\) 的norm为 \(\sqrt2\)，所以 \(\widehat{\mathbf a}=(-1,1)^T/\sqrt2\)，与自身dot product为1。原页的normalisation确实有平方根；原生提取丢掉根号，不能照抄成除以 \(\mathbf a^T\mathbf a\)。

原创组合变式：在(1,2)，gradient为 \((3,5)^T\)，沿上述unit direction的directional derivative为 \((-3+5)/\sqrt2=\sqrt2\)，最大directional derivative则为 \(\sqrt{34}\)。这是一个指定方向与最陡方向的区别。

p.28原图的部分basis展开把第二个坐标下标排成了 \(x_{21}\)，n维求和的偏导下标也没有随j变化。正式笔记统一使用

\[
\nabla f=\sum_{j=1}^n\mathbf e_j\,\frac{\partial f}{\partial x_j}.
\]

p.30中 \(f(x,y)=xy\) 的column展开把两项都印成了对x求偏导；第二项应对y。正确结果仍为 \(\nabla f=(y,x)^T\)，与该页代码中分别对x、y求导一致。

同页tangent等式已经含有因子 \(1/f_y\)，放大原图确认后不把它当作漏项。条件仍需补齐：\(f_y\ne0\)。在 \(f_y=0\) 但gradient非零时，\((f_y,-f_x)^T\)仍给出一个非零tangent direction，只是不能再用 \((1,-f_x/f_y)^T\) 参数化。

辅助：[一高数 · 方向导数与梯度](https://www.bilibili.com/video/BV1vZfKYeEii)（中文；核对定义约定），[3Blue1Brown · Gradient descent](https://www.3blue1brown.com/lessons/gradient-descent)（英语；算法部分属于扩展）。
