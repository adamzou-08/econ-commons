# M06 · Networks、adjacency powers 与数据的行列方向

状态：Frank指定段落已分析；原创3-node例子和p.36原图4-cycle均已核对。Incidence采用本章明确约定，未声称这是教师指定的唯一约定。

## 来源

Frank Week 2 PDF pp.11、32–34、36、39–43、60。已实读的主要正文为pp.32–34、39–43；p.34、36另核对原图。p.11在本章只用于范围定位；p.60的两张图见M12。。

## 1. 定义、约定与条件

Graph由nodes与links组成。固定node order；本章\(A_{ij}=1\)表示从i到j有directed edge，否则0。Undirected simple graph的A symmetric，且无self-loop时diagonal为0。不同教材可能transpose约定，必须先看“from/to”。

Weighted adjacency把1换成edge weight。若这些weights是transition probabilities，另外要求非负且每一行和为1；普通adjacency不满足这个normalisation，不能直接解释成概率。

## 2. 为什么powers数walks

\[
(A^2)_{ij}=\sum_k A_{ik}A_{kj}.
\]

每个乘积判断i→k→j是否存在，累加允许的middle nodes。Induction：若\((A^r)_{ik}\)数r-step walks，再乘\(A_{kj}\)为其接一条边，并按最后中间节点分类，得到\((A^{r+1})_{ij}\)。

此处是**walk**，可重复nodes和edges；若把path定义成不重复节点，就不能说matrix powers数simple paths。Weighted情形则是每条walk的weights乘积之和，不再是整数数量。

## 3. 原创完整例子与独立枚举

取edges 1→2、1→3、2→3、3→1：

\[
A=\begin{pmatrix}0&1&1\\0&0&1\\1&0&0\end{pmatrix},\qquad
A^2=\begin{pmatrix}1&0&1\\1&0&0\\0&1&1\end{pmatrix}.
\]

独立检查第一行：从1出发两步，1→2→3到3一次；1→3→1到1一次，没有到2的两步walk，故(1,0,1)。其余行同理。\(\operatorname{tr}(A^2)=2\)，对应以1或3为起点的closed two-step walks；同一无向边的两种起点会分别计数。

若令\(\mathbf f=(5,2,1)\)为row vector存储各节点的量，\(\mathbf fA=(1,5,7)\)：按column累加incoming contributions。若统一改用column存储，下一期为\(A^T\mathbf f\)。不能把存储方向改了却仍乘A。

变式：把1→3删除，重新判断\((A^2)_{11}\)和\((A^2)_{13}\)。前者从1变0，后者仍1；这是定位被删除edge经过哪些walk的检查。

## 4. 数据sample、distribution与outcome list

Outcome list列可能数值；probability vector给其weights；sample list列实际抽样观测，长度可大于outcome种类数。Population expectation为\(\sum_j p_jx_j\)，只有uniform时等于outcome的普通arithmetic mean。

在数据matrix中若rows为samples、columns为变量，column means描述每个变量；row means描述每个sample跨变量的均值，二者不能交换。Transposition会交换维度含义。对有不同单位的变量直接取row mean还需要说明其经济意义。

Frank p.34示范Mathematica的list操作，但一维list没有纸面row/column matrix的同样结构。根据[Wolfram官方Transpose文档](https://reference.wolfram.com/language/ref/Transpose.html)，对一维vector做Transpose仍得到该vector；需要先构造一个1×n的matrix，转置才得到n×1的matrix。该页“行已经变成列”的描述不能用来推断数组维度；MatrixForm只是显示形式。

例如软件表达式 `Transpose[{s}]` 中，外层list先把一维s包装成一行。这里保留代码写法是为解释软件输入；纸面数学仍用标准matrix排版。此结论为官方文档核对，本机没有运行Mathematica kernel，不把它记为软件实测。

另一个复现要点：原页使用delayed assignment生成新样本，重复显示、转置、求均值时可能得到不同的draws。若想比较同一份数据的row/column means，应先生成并固定一次数据，再从该对象计算。这是可重复分析的要求；不把原先“每次生成新样本”的教学意图误判为无条件的代码错误。

## 5. 应试选择

先画小图并定node order→写from/to约定→逐edge填A→检查symmetry、diagonal与degree→算要求的power→抽一项枚举walk核验。涉及probability时再检查row sums/column sums及row/column probability-vector方向。

辅助：[3Blue1Brown · Matrix multiplication](https://www.3blue1brown.com/lessons/matrix-multiplication)（英语，用composition帮助理解多步作用；没有把该视频当成network专讲）。

## 6. p.36原图：adjacency与incidence分开写

图上箭头为1→2、2→3、3→4、4→1。按固定node order 1,2,3,4，及本章from-row/to-column约定，

\[
A=\begin{pmatrix}0&1&0&0\\0&0&1&0\\0&0&0&1\\1&0&0&0\end{pmatrix},\qquad A^4=I_4.
\]

解释：从任何node出发都只有一条4-step walk，而且恰好返回自己；其他终点的计数为0。这与逐项matrix multiplication的结果一致。

**Oriented incidence** 另记为C：rows为nodes，columns按edges (1→2),(2→3),(3→4),(4→1)排列；每列在tail写−1，在head写+1：

\[
C=\begin{pmatrix}-1&0&0&1\\1&-1&0&0\\0&1&-1&0\\0&0&1&-1\end{pmatrix}.
\]

检查每列和为0，故 \(C^T\mathbf1=0\)。若采用head为−1的约定，整张C变号；若columns/nodes排列改变，则相应换行或换列。Unsigned incidence会把两个端点都记为+1，是另一种对象。

原页没有在这道图题旁明确incidence的符号/维度约定，因此这里给出的是**明示约定下的自写答案**。\(A^4\)用于adjacency；一般incidence为n×m，连square都未必成立，不能把它的powers当成walk counts。
