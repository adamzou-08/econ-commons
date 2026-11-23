# S02 · Conditional probability、Bayes与independence

状态：浙大4e本节PDF pp.24–31 OCR正文已读；p.29表格与公式原图已核对，例5答案独立重算。其他原页视觉范围见核验记录。

## 来源

浙大《概率论与数理统计》第四版，Chapter 1 §§5–6，PDF pp.24–31，印刷pp.14–21。本库以原页为公式依据，不沿用OCR丢失的complement bars。

## 1. 新定义与推导顺序

已知B发生，且\(P(B)>0\)，conditional probability为

\[
P(A\mid B)=\frac{P(A\cap B)}{P(B)}.
\]

分母是新参考总体。它不是\(P(B\mid A)\)，也不是“把A与B字母交换后数值不变”。直接重排得multiplication rule：\(P(A\cap B)=P(A\mid B)P(B)\)。多个events的chain rule逐次condition在此前全部events；每个使用的conditioning event需要正概率。

若\(B_1,\dots,B_m\)是partition，且所用\(P(B_i)>0\)，则

\[
A=\bigsqcup_i(A\cap B_i)\Rightarrow
P(A)=\sum_iP(A\mid B_i)P(B_i).
\]

若进一步\(P(A)>0\)，Bayes formula为

\[
P(B_i\mid A)=\frac{P(A\mid B_i)P(B_i)}{\sum_jP(A\mid B_j)P(B_j)}.
\]

Prior×likelihood先形成joint contribution，再normalise；不是直接normalise likelihood，除非priors恰好相等。

## 2. 原教材例5：表格重新定位与核验

PDF p.29/印刷p.19。三家供应商shares为0.15、0.80、0.05；对应defect rates为0.02、0.01、0.03。先定义B_i为supplier，D为defect。

| i | \(P(B_i)\) | \(P(D\mid B_i)\) | joint contribution |
|---|---:|---:|---:|
|1|0.15|0.02|0.003|
|2|0.80|0.01|0.008|
|3|0.05|0.03|0.0015|

由total probability，\(P(D)=0.0125\)。再分别除以0.0125，posterior=(0.24,0.64,0.12)。原页表格方向已视觉核对；三值之和1，且reconstruct各joint contributions，独立核验与书中所示答案一致。

解释：supplier 2的defect rate最小，却可能是抽到defect后最可能的来源，因为其base share最大。不要把最高likelihood等同最高posterior。

## 3. 原创variation：prior缺失时不能算唯一答案

如果只给defect rates，不给各supplier supply shares，则\(P(B_i\mid D)\)通常不能唯一确定。设shares为π_i，答案仍保留为\(\pi_i d_i/\sum_j\pi_jd_j\)。Uniform prior是额外建模假设，必须标注。

## 4. Independence的完整条件

A、B **independent** iff \(P(A\cap B)=P(A)P(B)\)，这个定义无需先除以概率。若\(P(B)>0\)，才等价\(P(A\mid B)=P(A)\)。Disjoint且两者概率都正时一定不independent。

Mutual independence要求每个至少两个events子集的交概率都等于概率乘积；pairwise independence不够。原创检验：两次fair independent toss，A=first H，B=second H，C=two tosses相同。三者各概率1/2，任意两者交概率1/4，但三者交概率1/4≠1/8，所以pairwise而非mutually independent。

## 5. 应试方法与自检

事件定义→条件方向→partition/树状joint contributions→total denominator→normalisation→检查0≤posterior≤1且和为1。若题给条件概率而未知prior，先说明不可识别的量，不能补一个数字。

辅助：[3Blue1Brown · Bayes theorem](https://www.3blue1brown.com/lessons/bayes-theorem)、[Veritasium · The Bayesian Trap](https://www.youtube.com/watch?v=R13BD8qKeTg)（英语；看base rates与reference group）。
