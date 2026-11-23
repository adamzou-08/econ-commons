# ECON0010 公式表

Mathematics for Economics。由项目知识库的公式索引整理，共 26 条。每条写明适用条件和出处；“核验”说明这一条是怎样检查过的。和老师的 slides / notes 冲突时，以原件为准。

## M01 · Sets、functions 与课程记号

### F-M01 · Power set cardinality

$$
|\mathcal P(A)|=2^{|A|}
$$

- **适用条件**：finite A; choose inclusion/exclusion independently
- **出处**：ECON0006-0010 2026-2027 Week 2.pdf p.4
- **核验**：independent counting argument; source text read
- **推导**：章节笔记 `01_sets_functions_and_notation.md`

## M02 · Vectors、matrix products 与 linear systems

### F-M02 · Matrix composition

$$
(AB)_{ij}=\sum_k a_{ik}b_{kj}
$$

- **适用条件**：A m×n, B n×p; vector multiplication compatible
- **出处**：ECON0006-0010 2026-2027 Week 2.pdf p.25,26,27
- **核验**：derived from composition; p26/27 original images checked
- **推导**：章节笔记 `02_vectors_matrices_and_linear_systems.md`

### F-M03 · Linear-system consistency

$$
\operatorname{rank}(A)=\operatorname{rank}([A\mid b])
$$

- **适用条件**：finite-dimensional system over R; n−rank(A) free parameters when consistent
- **出处**：ECON0006-0010 2026-2027 Week 2.pdf p.26,43
- **核验**：source overly strong solvability statement corrected using consistent/inconsistent singular counterexamples
- **推导**：章节笔记 `02_vectors_matrices_and_linear_systems.md`

### F-M04 · 2×2 inverse

$$
A^{-1}=\frac1{ad-bc}\begin{pmatrix}d&-b\\-c&a\end{pmatrix}
$$

- **适用条件**：square A; ad−bc≠0
- **出处**：ECON0006-0010 2026-2027 Week 2.pdf p.26,49
- **核验**：original page checked and example product/residual independently calculated
- **推导**：章节笔记 `02_vectors_matrices_and_linear_systems.md`

## M03 · Determinant、eigenvalues 与 matrix powers

### F-M05 · Cofactor inverse

$$
A^{-1}=C^T/\det A
$$

- **适用条件**：C includes sign (−1)^(i+j); det A≠0
- **出处**：ECON0006-0010 2026-2027 Week 2.pdf p.48,49
- **核验**：adjugate identity derived; p49 example source typo recorded
- **推导**：章节笔记 `03_determinant_eigenvalues_and_powers.md`

### F-M06 · Eigenvalue equation

$$
\det(A-\lambda I)=0
$$

- **适用条件**：A square; eigenvector nonzero; roots counted with algebraic multiplicity over C
- **出处**：ECON0006-0010 2026-2027 Week 2.pdf p.54,55
- **核验**：derived from nonzero kernel; p55 original checked
- **推导**：章节笔记 `03_determinant_eigenvalues_and_powers.md`

### F-M07 · Trace and determinant spectrum

$$
\operatorname{tr} A=\sum\lambda_j,\quad\det A=\prod\lambda_j
$$

- **适用条件**：square matrix; eigenvalues with algebraic multiplicity; diagonalizability not required
- **出处**：ECON0006-0010 2026-2027 Week 2.pdf p.54,55
- **核验**：2×2 polynomial verified; general coefficient identities stated, not fully proved here
- **推导**：章节笔记 `03_determinant_eigenvalues_and_powers.md`

### F-M08 · Matrix powers

$$
A^k=PD^kP^{-1}
$$

- **适用条件**：diagonalizable A; k nonnegative integer; invertible P
- **出处**：ECON0006-0010 2026-2027 Week 2.pdf p.54
- **核验**：independent original example k=0,1,2 checked; source p54 is eigenvalue prerequisite, not full power theorem
- **推导**：章节笔记 `03_determinant_eigenvalues_and_powers.md`

## M04 · Differentiability → linear map → gradient → directional derivative

### F-M09 · Differentiability

$$
f(p+h)-f(p)=Df_p(h)+o(\|h\|)
$$

- **适用条件**：p interior; Df_p linear; partial existence alone insufficient
- **出处**：高等数学教材下册【第七版】【高清OCR可检索版本】.pdf p.79,80；ECON0006-0010 2026-2027 Week 2.pdf p.27
- **核验**：selected original pages checked; counterexample independently derived
- **推导**：章节笔记 `04_differentiability_gradient_and_chain_rule.md`

### F-M10 · Directional derivative

$$
D_vf(p)=\nabla f(p)^Tv
$$

- **适用条件**：f differentiable at p; fixed v; unit norm for per-distance derivative
- **出处**：ECON0006-0010 2026-2027 Week 2.pdf p.28,29；高等数学教材下册【第七版】【高清OCR可检索版本】.pdf p.113
- **核验**：derived by h=tv with remainder; one-sided vs two-sided convention explicit
- **推导**：章节笔记 `04_differentiability_gradient_and_chain_rule.md`

### F-M11 · Chain rule

$$
D(F\circ g)=DF\,Dg
$$

- **适用条件**：inner and outer functions differentiable at corresponding points; compatible dimensions
- **出处**：ECON0006-0010 2026-2027 Week 2.pdf p.28,30
- **核验**：independent composite example including direct x path
- **推导**：章节笔记 `04_differentiability_gradient_and_chain_rule.md`

## M05 · Taylor、Hessian、quadratic forms 与 unconstrained optimisation

### F-M12 · Second-order Taylor

$$
f(p+h)=f(p)+\nabla f(p)^Th+\tfrac12h^TH_f(p)h+o(\|h\|^2)
$$

- **适用条件**：C² near p sufficient; h keeps segment in domain
- **出处**：ECON0006-0010 2026-2027 Week 2.pdf p.50,51,52
- **核验**：restriction proof; independent quadratic identity check
- **推导**：章节笔记 `05_taylor_hessian_and_optimisation.md`

### F-M13 · Quadratic-form derivatives

$$
\nabla(x^TAx)=(A+A^T)x,\quad H=A+A^T
$$

- **适用条件**：constant real A; equals 2A only if symmetric
- **出处**：ECON0006-0010 2026-2027 Week 2.pdf p.29,32,50
- **核验**：explicit component derivation; source symmetry restored
- **推导**：章节笔记 `05_taylor_hessian_and_optimisation.md`

### F-M14 · Unconstrained SOC

$$
H\succ0\Rightarrow\text{strict local min};\ H\prec0\Rightarrow\text{strict local max}
$$

- **适用条件**：C², interior stationary point; semidefinite is only necessary, generally inconclusive
- **出处**：ECON0006-0010 2026-2027 Week 2.pdf p.52,53,55
- **核验**：source originals checked; quartic counterexamples independently verified
- **推导**：章节笔记 `05_taylor_hessian_and_optimisation.md`

## M06 · Networks、adjacency powers 与数据的行列方向

### F-M15 · Adjacency walk count

$$
(A^k)_{ij}=\#\{k\text{-step walks }i\to j\}
$$

- **适用条件**：unweighted 0/1 adjacency, row=from; repetition permitted
- **出处**：ECON0006-0010 2026-2027 Week 2.pdf p.41,42,43
- **核验**：induction plus independent enumeration in 3-node example
- **推导**：章节笔记 `06_networks_and_data_orientation.md`

### F-M29 · Oriented incidence convention

$$
C_{ve}=-1\text{ at tail},+1\text{ at head};\ C^T\mathbf1=0
$$

- **适用条件**：loop-free directed graph; rows nodes, columns edges; signs explicitly chosen by project
- **出处**：ECON0006-0010 2026-2027 Week 2.pdf p.36
- **核验**：original graph arrows viewed; column sums and adjacency A4 checked
- **推导**：章节笔记 `06_networks_and_data_orientation.md`

## M07 · Constrained optimisation：从可行方向推导Lagrange与SOC

### F-M16 · Lagrange FOC

$$
\nabla f=\lambda\nabla g,\quad g=c
$$

- **适用条件**：C¹, interior relative to regular equality manifold; ∇g≠0
- **出处**：高等数学教材下册【第七版】【高清OCR可检索版本】.pdf p.124,125
- **核验**：independent tangent-normal derivation; source page bounds from prior selected study, not per-equation verification
- **推导**：章节笔记 `07_constrained_optimisation_and_tangent_soc.md`

### F-M17 · Equality-constrained SOC

$$
v^T(H_f-\lambda H_g)v
$$

- **适用条件**：C² regular equality constraint; v tangent with ∇g^Tv=0; strict negativity sufficient for local max
- **出处**：高等数学教材下册【第七版】【高清OCR可检索版本】.pdf p.124,125
- **核验**：independent feasible-path second derivative and ellipse global check; not attributing exact SOC proof to these source pages
- **推导**：章节笔记 `07_constrained_optimisation_and_tangent_soc.md`

## M08 · Class 1：economic functions、profit与Mathematica核验

### F-M18 · Power-production optimal input

$$
x^*=(10p\alpha/c)^{1/(1-\alpha)}
$$

- **适用条件**：p,c>0;0<alpha<1;x≥0; F=10x^alpha
- **出处**：ECON0006-0010 2026-2027 Class 1.pdf p.6,7
- **核验**：FOC/SOC, endpoint and profit identity independently derived
- **推导**：章节笔记 `08_class1_economic_models_and_mathematica.md`

### F-M19 · Expectation of random quadratic roots

$$
Ex_+=2\sqrt2/3,\quad Ex_-=(2-2\sqrt2)/3
$$

- **适用条件**：xi density2xi on[0,1]; roots of x²−xi x−1/4=0
- **出处**：ECON0006-0010 2026-2027 Class 1.pdf p.8,9
- **核验**：density normalization, substitution integral, root-sum check
- **推导**：章节笔记 `08_class1_economic_models_and_mathematica.md`

## M09 · First-order difference/ODE：stationary state与stability

### F-M20 · Affine scalar recurrence

$$
y_t=y^*+r^t(y_0-y^*),\ y^*=b/(1-r)
$$

- **适用条件**：r≠1; y_next=r y+b; integer t≥0; cases r±1 separate
- **出处**：amet.pdf p.89,90
- **核验**：original source images and initial-value/substitution check
- **推导**：章节笔记 `09_first_order_dynamics_and_stability.md`

## M10 · Matrix dynamics、matrix exponential与linearisation

### F-M21 · Affine matrix recurrence

$$
x_t=B^tx_0+\sum_{j=0}^{t-1}B^jb
$$

- **适用条件**：B square, column b; no inverse required
- **出处**：amet.pdf p.95,96
- **核验**：induction; correct factor order replaces source dimension error
- **推导**：章节笔记 `10_matrix_dynamics_exponential_and_linearisation.md`

### F-M22 · Matrix exponential

$$
e^{At}=\sum_{k=0}^\infty (At)^k/k!,\quad\det e^{At}=e^{t\operatorname{tr}A}
$$

- **适用条件**：finite square A; spectral outer-product form requires extra assumptions; logarithm requires branch/domain
- **出处**：amet.pdf p.51,52
- **核验**：norm convergence argument; derivative and determinant identity; p52 source typo checked
- **推导**：章节笔记 `10_matrix_dynamics_exponential_and_linearisation.md`

### F-M23 · Affine linear ODE solution

$$
x(t)=e^{At}x_0+\int_0^t e^{A(t-s)}b\,ds
$$

- **适用条件**：constant A,b; continuous time; inverse optional
- **出处**：amet.pdf p.104
- **核验**：differentiate and check t0; original example exponential checked algebraically
- **推导**：章节笔记 `10_matrix_dynamics_exponential_and_linearisation.md`

## M11 · Comparative statics、implicit function与envelope theorem

### F-M24 · Implicit comparative statics

$$
D_\theta x^*=-[D_xF]^{-1}D_\theta F
$$

- **适用条件**：F C1; nonsingular derivative in endogenous variables; local solution branch
- **核验**：independent differentiation; implicit-function theorem invoked explicitly
- **推导**：章节笔记 `11_comparative_statics_and_envelope.md`

### F-M25 · Constrained envelope

$$
V_\theta=f_\theta-\lambda g_\theta=\mathcal L_\theta
$$

- **适用条件**：smooth regular optimum/multiplier branch; L=f−lambda g; evaluate at solution
- **出处**：amet.pdf p.154,155,156
- **核验**：chain-rule proof; independent log-utility value function check; scope restored
- **推导**：章节笔记 `11_comparative_statics_and_envelope.md`
