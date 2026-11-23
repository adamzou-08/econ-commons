# 视频链接 · ECON0010

按知识点整理的原作者视频。先写下观看目的，看完回答“看完问自己”。

## Linear transformation · 3Blue1Brown

[Linear transformations and matrices | Chapter 3, Essence of linear algebra](https://www.youtube.com/watch?v=kYB8IZa5AuE)

- **观看目的**：理解 matrix columns 为什么记录 basis vectors 的像，以及线性组合为什么决定乘法规则。
- **看完问自己**：给出新的 basis vectors 的像时，能否不背逐项规则，求出一个新向量的像？如果换成非线性函数，这个重建步骤为什么可能失效？
- **前置与范围**：需要 vector coordinates 和 linear combination；本节聚焦二维情形。

## Inverse matrix · 3Blue1Brown

[Inverse matrices, column space and null space | Chapter 7, Essence of linear algebra](https://www.youtube.com/watch?v=uQhTuRlWMxw)

- **观看目的**：理解 inverse 与信息恢复，并区分 singular system 的无解和多解。
- **看完问自己**：保持同一个 singular matrix，只改变右端向量，为什么解的存在性可能改变？若已有一个解，怎样利用 null space 得到另一个解？
- **前置与范围**：需要 matrix-vector multiplication；视频还讨论 rank、column space 和 null space，可能超出当前考核范围。

## Gaussian elimination · MIT OCW

[Lecture 2: Elimination with matrices](https://ocw.mit.edu/courses/18-06-linear-algebra-spring-2010/resources/lecture-2-elimination-with-matrices/)

- **观看目的**：理解 elimination 每一步的目的，以及 pivot position 为零时怎样判断和处理。
- **看完问自己**：Pivot position 为零是否必然无唯一解？一次 row operation 为什么必须同步改变右端？怎样区分 0=0 与 0=1？
- **前置与范围**：需要 linear systems；推荐的是整节 lecture，后半节 matrix 表达可能比本知识单元更深入。

## Taylor polynomial · 3Blue1Brown

[Taylor series | Chapter 11, Essence of calculus](https://www.youtube.com/watch?v=3d6DsjIBzJ4)

- **观看目的**：理解 Taylor coefficients 如何由匹配导数产生，以及局部近似和 convergence 的区别。
- **看完问自己**：为什么 c₂ 不是直接等于 f″(0)？若把展开中心改成 a，为什么使用 (x−a) 的幂？有限阶近似和 infinite series 等于函数分别需要检查什么？
- **前置与范围**：需要 derivative 与 second derivative；series 与 convergence 可能超出本周范围。

## Derivative · MIT OCW

[Clip 3: Linear Approximation and the Definition of the Derivative](https://ocw.mit.edu/courses/18-01sc-single-variable-calculus-fall-2010/resources/clip-3-linear-approximation-and-the-definition-of-the-derivative/)

- **观看目的**：看清 derivative 的极限定义怎样连接到有限位移的 linear approximation。
- **看完问自己**：为什么有限 h 下不能直接把差商写成 f′(9)？如果需要确定误差不超过某个数，还需要什么信息？
- **前置与范围**：需要 derivative 的定义；官方页面是原 lecture 的指定 clip。

## Directional derivative · MIT OCW

[Session 38 Clip: Directional Derivatives](https://ocw.mit.edu/courses/18-02sc-multivariable-calculus-fall-2010/resources/clip-directional-derivatives/)

- **观看目的**：理解任意方向导数如何通过直线路径计算，以及 unit speed 为什么重要。
- **看完问自己**：把方向向量放大五倍时，随参数的变化率怎样改变？为什么 unit direction 的归一化能区分方向与速度？L(u) 和 gradient 各是什么类型的对象？
- **前置与范围**：需要 partial derivatives 与 chain rule；官方 clip 比本次研究的字幕段落更长。
