# M12 · Week 2 applications与逐页覆盖核对

状态：本轮补读后，Frank Week 2共60页的可得抽取文字均已读取并映射；仅选定原页完成视觉检查，Practice编号至125，尚未逐题核验。公式图片/Mathematica输出不因文字读取而自动通过。

## 来源

Frank Week 2 2026/27，PDF pp.1–60。本章新增实质内容主要在pp.9–14、18–22、35、38、56–60；前面各知识单元见M01–M06。这里不把文档里的上网、执行代码等练习指令当作项目操作命令。

## 1. 完整主题覆盖与当前核验边界

| PDF页 | 内容 | 已存笔记 / 仍需做 |
|---|---|---|
|1–5|Motivation、sets、maps、functions|M01；p.5术语原图已查，保留课程/标准记号区别|
|6–8|Vectors、basis、dot product、graphics|M02；软件图形命令未运行|
|9–14|Discrete probability、samples、markets、data、nested lists|M01/M06/M12；tensor属扩展，不列为当周考试核心|
|15–17|Supply-demand equations、symbolic coefficients|M02；参数零值分支须保留|
|18–22|Budget substitution、list/set quiz、chains|本章；图形题仍需逐题原图检查|
|23–27|Independence、matrix products、inverse|M02/M03；Practice52独立解答已核验|
|27–32|Partials、gradient、Hessian、quadratic forms|M04/M05；已记录可微性定义问题|
|32–35|Sample simulations、row/column、pseudo-code|M06；sample size n与simulation repetitions M分开|
|36–38|Gaussian elimination、inverse、data import/export|M02；file exchange部分为课件标明非考试内容|
|39–43|Graphs、weighted adjacency、walks|M06；row-from约定|
|43–49|Determinant geometry、cofactors、inverse|M03；原文sign/cofactor错误已核对|
|49–55|FOC、Taylor、Hessian signs、eigenvalues|M03/M05；nonsymmetric Hessian例需正式更正|
|56–59|Opinion model、two-input firm|本章完整重推；部分原页视觉仍待查|
|60|Adjacency spectrum、complex eigenvalues|本章；末尾两个graph已检查原图；逐项答案见题库记录|

上表是内容覆盖，不是逐题答案全覆盖。Source label“Exam relevant”只针对此课件版本；后续正式exam说明优先。

## 2. Budget substitution原例：完整条件与求解

课件pp.19–20给u(x,y)=xy，x,y≥0，prices p₁,p₂>0，budget B>0。由于存在positive utility的feasible bundle，optimum不会选x=0或y=0；interior monotonicity让budget bind：p₁x+p₂y=B。

Substitute \(y=(B-p_1x)/p_2\)，保留domain\(0\le x\le B/p_1\)：

\[
u(x)=\frac{Bx-p_1x^2}{p_2},\quad
u'(x)=\frac{B-2p_1x}{p_2},\quad
u''(x)=-\frac{2p_1}{p_2}<0.
\]

所以\(x^*=B/(2p_1)\)，\(y^*=B/(2p_2)\)，\(u^*=B^2/(4p_1p_2)\)。两端utility为0，interior candidate为唯一global max。改成\(\sqrt{xy}\)时因为sqrt在nonnegative values严格递增，optimal bundle不变；utility数值与marginal utility表示会变。

若B=0则唯一feasible bundle为0，不使用interior FOC；某price=0可能导致unbounded demand，不能照搬分母含price的公式。

## 3. Nonsymmetric R如何进入scalar quadratic objective

课件pp.56–57给\(u(\sigma)=\eta^T\sigma-\frac12\sigma^TR\sigma\)，

\[
R=\begin{pmatrix}1/2&-1/4\\-1/5&1/3\end{pmatrix}.
\]

Scalar objective只看symmetric part：

\[
M=\frac{R+R^T}{2}=\begin{pmatrix}1/2&-9/40\\-9/40&1/3\end{pmatrix}.
\]

因此gradient=η−Mσ、Hessian=−M。不能误写η−Rσ。\(\det M=557/4800>0\)，M₁₁>0，所以M positive definite。无额外bounds的σ∈R²上，唯一global maximum为

\[
\sigma^*=\frac1{557}\begin{pmatrix}1600&1080\\1080&2400\end{pmatrix}\eta.
\]

直接matrix multiplication给\(MM^{-1}=I\)，并可complete square核验global max。如果另有opinion bounds，需按约束重新求解；cross terms存在时逐坐标clipping不自动最优。

## 4. Two-input firm：完整解法与smart SOC

课件pp.57–59：\(\pi(k,l)=10k^{1/3}l^{1/3}-rk-wl\)，r,w>0，k,l≥0。先在interior求FOC：

\[
\frac{10}{3}k^{-2/3}l^{1/3}=r,\qquad
\frac{10}{3}k^{1/3}l^{-2/3}=w.
\]

除两式得l/k=r/w；代回得

\[
k^*=\frac{(10/3)^3}{r^2w},\qquad l^*=\frac{(10/3)^3}{rw^2}.
\]

Hessian在此点为

\[
H=\frac9{500}\begin{pmatrix}-r^3w&r^2w^2/2\\r^2w^2/2&-rw^3\end{pmatrix}.
\]

其trace<0，det=\(243r^4w^4/10^6>0\)；H symmetric保证eigenvalues real，故两者都负。2×2可用此符号法，不必解复杂roots。对k,l>0一般H也negative definite，目标strictly concave；边界profit≤0，候选profit>0，所以唯一global max。

给定原页w=2、r=3/2：\(k^*=2000/243\)，\(l^*=500/81\)，profit=1000/81。独立核验用Euler homogeneity：每个factor payment=output revenue/3，因此总profit=output revenue/3，且rk*=wl*=1000/81。

Variation：若production改成\(10(\frac13\log k+\frac23\log l)\)，FOC分别为\(10/(3k)=r\)、\(20/(3l)=w\)，解k*=10/(3r)、l*=20/(3w)。两个模型虽相似，production levels与最佳inputs不同，不能把log transformation当同一technology。

## 5. Network spectrum与incidence的补充约定

pp.60第一network 1→2→3→1的adjacency C满足C³=I；characteristic equationλ³−1=0，eigenvalues为1、\((-1\pm i\sqrt3)/2\)。另一network 1→2、3→2、3→1是acyclic，最多两步walk，A³=0，eigenvalues全0。Spectrum可以揭示这些结构差异，但一般不能唯一确定graph；不能据此宣称“eigenvalues知道所有具体edges”。

课件p.36要求incidence matrix，却未在已读文字中给完整sign convention。项目补充定义：n-node、m-edge、无self-loop graph，可用n×m unsigned incidence（edge两端填1），或oriented incidence（tail−1、head+1）。前者每column和2，后者和0；必须明确选哪种。不能只说incidence而假定唯一约定，也不凭抽取文字猜图中edge方向。

## 6. 后续实际待办

Practice编号至125，尚未全部正确转写/解答。接着按原页逐题登记，优先quarantine p.55的Practice115、继续核查p.36 incidence约定、核验Mathematica实现。软件示例里1D list、row/column、delayed random sample的实际行为仍需在kernel中验证；目前仅确认数学含义和纸面解法。
