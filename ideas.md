# A machine-checked analytic framework for de novo hippocampal memory writing, with a falsifiable protocol specification
 
**Abstract**
 
Optogenetic engram studies in rodents have shown that reactivating a sparse neuronal ensemble can be sufficient to drive recall, and that pairing such an ensemble with an aversive outcome can produce a memory of an event that did not occur. In parallel, multi-input multi-output (MIMO) hippocampal prostheses have facilitated memory encoding in humans by delivering model-derived patterns to CA1. These two lines are frequently cited together as evidence that writing a specified, novel memory into a human hippocampus is near at hand. They do not jointly support that inference: the engram results are rodent and optogenetic, whereas the human prosthesis result is facilitation of a participant's own neural codes, and we are aware of no published demonstration of electrically writing specified novel content into human hippocampus. This article does two things. First, it isolates the quantitative core that any write-and-verify protocol must compute — similarity and error functionals, manifold-constraint geometry, a multiplicative risk budget, conjugate evidence updating, a finite-difference closed-loop corrector, regularised pattern synthesis, aggregation of verification statistics, and a reinstatement index — and establishes thirty propositions about it as machine-checked theorems in Lean 4 with mathlib. Among the results: cosine fidelity is bounded by Cauchy–Schwarz, so every fidelity threshold is well posed; the off-manifold residual is provably the distance to the manifold and is uniquely determined; the risk budget is bounded above by its weakest factor; the Beta-binomial posterior mean is a convex combination of prior mean and observed rate and therefore cannot move past the data; the finite-difference Jacobian is exact for an affine response model at any nonzero probe amplitude; the gradient update strictly reduces response error under an explicit step-size bound; the ridge normal equation has a unique minimiser; and the reinstatement index is exactly the least-squares regression slope. Second, it specifies a protocol whose pre-registered decision rules are derived from those propositions rather than asserted alongside them. We state explicitly which quantities remain unmeasured — the minimum viable CA3 seed fraction, human hippocampal manifold dimensionality, and whether manifold constraints govern stimulation-evoked as opposed to decoder-learned activity — and we removed from an earlier draft of this material every claim, parameter and design element that could not be traced either to a resolved citation or to a checked proof. The Lean development compiles against a pinned toolchain and contains no `sorry` and no additional axioms beyond those of mathlib.
 
**Keywords:** hippocampal prosthesis, engram, memory writing, neural manifold, sharp-wave ripple, formal verification, Lean 4, pre-registration
 
---
 
## 1. Introduction
 
Memory failure carries a large and growing clinical burden. An estimated 57.4 million people were living with dementia in 2019, projected to reach 152.8 million by 2050 (Nichols et al., 2022), and traumatic brain injury affects on the order of 69 million people each year (95% CI 64–74 million), with memory impairment a cardinal symptom (Dewan et al., 2019). Against that background, three experimental programmes have made the idea of a memory prosthesis concrete.
 
**Engram biology.** Memories are supported by sparse, distributed neuronal ensembles whose reactivation can be sufficient for recall. Optogenetic stimulation of a dentate-gyrus ensemble labelled during contextual fear conditioning elicits the conditioned response in a neutral context (Liu et al., 2012), and pairing reactivation of a context-A ensemble with footshock delivered in context B produces subsequent fear of context A — a memory of an event that never happened (Ramirez et al., 2013). Engram cells retain stored information even when consolidation is blocked by protein-synthesis inhibition, implying that the trace resides in connectivity rather than only in ongoing activity (Ryan et al., 2015). Allocation to an engram is competitive and governed by intrinsic excitability under CREB control (Han et al., 2007), a mechanism since confirmed in CA1 by calcium imaging (Mocle et al., 2024). Behavioural profiles elicited by natural recall and by optogenetic reactivation of the same ensemble are closely matched, indicating shared downstream machinery (Park et al., 2024), and associations between stored representations can be created without corresponding sensory experience (Ohkawa et al., 2015; Vetere et al., 2019). Astrocyte ensembles co-engage with neuronal ensembles and independently modulate recall (Williamson et al., 2024).
 
**The MIMO hippocampal prosthesis.** The nonlinear transformation performed by CA3→CA1 circuitry during encoding can be captured by Volterra–Poisson kernels fitted to simultaneously recorded input and output spike trains (Song et al., 2007, 2009). Patterns predicted by such a model, delivered as electrical stimulation to CA1, restored memory function in rats after pharmacological blockade (Berger et al., 2011), facilitated rule-controlled delayed match-to-sample performance in non-human primates (Hampson et al., 2013; Deadwyler et al., 2017), and facilitated short-term memory and delayed recognition in humans undergoing intracranial monitoring for drug-resistant epilepsy (Hampson et al., 2018). Facilitation has since been reported for specific stimulus features and categories (Roeder et al., 2024), and category information can be decoded from distributed temporal codes in human hippocampal neurons (She et al., 2025). Critically for translation, the MIMO framework uses electrical stimulation only.
 
**Closed-loop stimulation.** Stimulation of lateral temporal cortex triggered by a classifier detecting poor encoding states increased the relative probability of item recall (Ezzyat et al., 2018), direct hippocampal stimulation during verbal associative encoding enhanced subsequent recollection (Jun et al., 2019), and deep brain stimulation time-locked to endogenous medial-temporal slow waves during sleep improved declarative recognition, whereas the same stimulation without precise time-locking did not (Geva-Sagiv et al., 2023).
 
### 1.1 What these results do not jointly establish
 
These programmes are often assembled into an argument that de novo memory writing in humans is imminent. The assembly does not go through, for three reasons that this article treats as the organising constraints rather than as caveats.
 
First, a **species and modality gap**. The engram-writing demonstrations are rodent and optogenetic; optogenetics achieves content specificity by targeting a genetically defined cell population. The human prosthesis result is facilitation of a participant's *own* codes by electrical stimulation. Neither licenses the inference that electrical stimulation can write specified content into human hippocampus, and we are aware of no published report that it can.
 
Second, an **extrapolation gap**. Every MIMO demonstration shares a structure in which the participant experiences a stimulus, encodes it naturally, and stimulation improves the fidelity of the resulting code. Generating a code for content never experienced is an extrapolation beyond the fitted model's training distribution, and the fitted model carries no guarantee there.
 
Third, a **specificity gap**. Intracortical microstimulation is not cell-type selective: it recruits excitatory and inhibitory neurons through direct, antidromic and polysynaptic pathways, with spatiotemporal activation patterns that depend on waveform and frequency (Hughes et al., 2026), and it directly activates sparse, distributed populations rather than a contiguous sphere of tissue (Histed et al., 2009).
 
A fourth constraint is empirical heterogeneity in the stimulation literature itself. Entorhinal deep brain stimulation improved spatial memory in one study in which hippocampal stimulation was ineffective (Suthana et al., 2012), whereas 50 Hz macrostimulation of hippocampus and entorhinal region significantly impaired memory across 49 patients (Jacobs et al., 2016); theta-burst microstimulation of the entorhinal area improved memory specificity (Titiz et al., 2017); and right entorhinal white-matter stimulation enhanced visual memory while adjacent grey matter and left-sided stimulation did not (Mankin et al., 2021). These reports are not reconciled here. Taken together they establish that the sign of a memory-stimulation effect depends on site, current, frequency and phase, which is a reason to design for detection of impairment as well as facilitation.
 
### 1.2 Contribution
 
Given that the empirical case for de novo writing is not yet made, the useful contribution is not another argument that it will work. It is to make the *quantitative apparatus* of a write-and-verify protocol precise enough to be checked, and then to derive decision rules from it.
 
We therefore (i) formalise the analytic core of such a protocol in Lean 4 with mathlib, proving thirty propositions about the functionals a protocol must compute; (ii) state the empirical premises of the protocol with each traced to a resolved citation; (iii) specify a protocol whose pre-registered rules follow from the propositions; and (iv) state what the framework cannot establish.
 
The point of mechanised proof here is specific and limited. It does not make the biology more likely to work. It removes a class of error that is otherwise easy to make and hard to catch in peer review: a threshold applied to an unbounded quantity, an index described as a regression coefficient that is not one, a "probability" that can exceed one, a posterior update that can move past the data, or a corrector that is not guaranteed to reduce the error it is supposed to reduce. Each of those is a defect in the specification, not in the experiment, and each is decidable in advance.
 
---
 
## 2. Scope and evidential standard
 
This article was produced from a larger body of design notes by applying a uniform standard, stated here so that readers can see what was excluded and why.
 
**Equations.** Every displayed mathematical relation in this article corresponds to a definition and at least one theorem in the accompanying Lean 4 development (§8). A relation that could not be stated and proved was removed rather than retained informally. Of eighteen displayed relations in the source notes, seventeen are represented here; one — a bare numeric cut on replay fidelity — carries no mathematical content independent of the threshold-calibration procedure that replaces it (§5.4) and was dropped.
 
**Empirical claims.** Every empirical claim traces to a reference whose digital object identifier resolves at Crossref to the work cited, with first author, year and title in agreement, and none of the cited works carries a retraction notice. Claims that survived in the source notes only as attributions without a resolvable source were removed.
 
**Parameters.** Numeric parameters that the source notes themselves identify as illustrative placeholders without empirical derivation were removed rather than reproduced. This includes the per-factor prior values in the risk budget, the fidelity cuts of 0.80 and 0.70, the pre-existence cut of 0.20, a per-electrode complication rate, and the microwire count and diameter of hybrid depth electrodes. Where such a number served a function, it is replaced by the procedure that should generate it (a null-calibrated percentile, §5.4) rather than by another number.
 
**Design elements.** Proposed mechanisms with neither supporting evidence nor formal content were removed. This includes grid-cell "memory palace" addressing, memory authentication watermarks, index-first writing strategies, associative bridging, preplay exploitation, inhibitory landscape engineering, and the non-invasive consumer hardware tier.
 
**Internal consistency.** Reporting that two studies disagree is not an internal contradiction, and such disagreements are reported (§1.1). What has been eliminated is the paper asserting incompatible things in its own voice: in particular, the source notes in places treated manifold confinement, attractor formation and MIMO extrapolation as established and in other places as open; here they are open throughout.
 
---
 
## 3. The formal framework
 
Throughout, $E$ and $F$ are real inner product spaces, written additively, with inner product $\langle\cdot,\cdot\rangle$ and induced norm $\|\cdot\|$. Population activity vectors, template patterns and stimulation current vectors are elements of such spaces; where a finite channel count matters we use $\mathbb{R}^{n}$ with the standard inner product. Each proposition below names the corresponding Lean theorem; §8 gives the correspondence table and the verification conditions.
 
### 3.1 Similarity, error and dissimilarity functionals
 
Retrieval fidelity, replay fidelity, template orthogonality and the closed-loop error are all built from one functional.
 
**Definition 1 (similarity).** For $x, y \in E$,
$$\operatorname{sim}(x,y) \;=\; \frac{\langle x, y\rangle}{\|x\|\,\|y\|}.$$
 
The convention $\operatorname{sim}(x,y)=0$ when either argument vanishes follows from division by zero in the formal development and is harmless: a null population vector carries no content to match.
 
**Proposition 1 (symmetry).** $\operatorname{sim}(x,y)=\operatorname{sim}(y,x)$. *(`cosSim_comm`)*
 
**Proposition 2 (boundedness).** $|\operatorname{sim}(x,y)| \le 1$ for all $x,y$. *(`abs_cosSim_le_one`)*
 
Proposition 2 is Cauchy–Schwarz. It is the proposition on which every fidelity threshold in the protocol depends: without it, a cut such as "fidelity exceeds $\tau$" is a cut on a quantity with no known range, and the corresponding null calibration has no reference scale.
 
**Proposition 3 (calibration).** If $x \ne 0$ then $\operatorname{sim}(x,x)=1$. *(`cosSim_self`)*
 
**Proposition 4 (gain invariance).** For $c > 0$, $\operatorname{sim}(c\,x, y)=\operatorname{sim}(x,y)$ and $\operatorname{sim}(x, c\,y)=\operatorname{sim}(x,y)$. *(`cosSim_smul_left`, `cosSim_smul_right`)*
 
Proposition 4 is what permits fidelity to be compared across sessions and across channels with different gains, and it is the reason the protocol does not need an absolute amplitude calibration for the fidelity readout.
 
**Definition 2 (closed-loop error).** For a measured response $r$ and target pattern $p$,
$$e(r,p) \;=\; 1 - \operatorname{sim}(r,p).$$
 
**Proposition 5 (error range).** $0 \le e(r,p) \le 2$, with $e(r,p)=0$ if and only if $\operatorname{sim}(r,p)=1$. *(`loopError_mem_Icc`, `loopError_eq_zero_iff`)*
 
The upper endpoint corresponds to an exactly anticorrelated response. Proposition 5 fixes the scale on which the corrector of §3.5 operates.
 
**Definition 3 (representational dissimilarity).** For mean-centred response vectors $u, v$,
$$D(u,v) \;=\; 1 - \rho(u,v), \qquad \rho(u,v) = \operatorname{sim}(u,v),$$
the Pearson correlation of the uncentred vectors being the cosine similarity of their centred counterparts.
 
**Proposition 6 (dissimilarity is well formed).** $0 \le D(u,v) \le 2$; $D(u,v)=D(v,u)$; and $D(u,u)=0$ for $u \ne 0$. *(`rsaDissim_mem_Icc`, `rsaDissim_comm`, `rsaDissim_self`)*
 
Proposition 6 establishes that the matrix $D$ used for representational similarity analysis (Nili et al., 2014) has the properties a dissimilarity matrix is assumed to have, which is required before any schema-geometry comparison is interpretable.
 
### 3.2 The manifold constraint
 
Population activity during behaviour is confined to low-dimensional manifolds set by intrinsic connectivity (Gallego et al., 2017), and such manifolds are stable over months in motor cortex (Gallego et al., 2020). When a subject must produce activity patterns outside the intrinsic manifold through a brain–computer interface, learning is markedly impaired relative to within-manifold targets (Sadtler et al., 2014). The protocol therefore constrains injected patterns to the estimated manifold and measures the residual. The geometry of that residual is the content of this section.
 
Let $K \subseteq E$ be a subspace (the estimated manifold) and suppose a pattern $p$ admits an orthogonal decomposition $p = m + r$ with $m \in K$ and $\langle r, k\rangle = 0$ for every $k \in K$. Write $d_\perp(p,K) = \|r\|$.
 
**Proposition 7 (Pythagorean split).** $\|p\|^2 = \|m\|^2 + \|r\|^2$. *(`norm_sq_decomp`)*
 
**Proposition 8 (the residual is the distance).** For every $m' \in K$, $\|r\| \le \|p - m'\|$. *(`norm_residual_le`)*
 
**Proposition 9 (soundness and completeness of the on-manifold test).** $p \in K$ if and only if $r = 0$. *(`mem_iff_residual_eq_zero`)*
 
**Proposition 10 (well-definedness).** If $p = m_1 + r_1 = m_2 + r_2$ are both orthogonal decompositions with respect to $K$, then $r_1 = r_2$. *(`residual_unique`)*
 
Propositions 8 and 10 together are what make the tolerance criterion $d_\perp(p,K) < \epsilon$ meaningful. Proposition 8 says the quantity being thresholded is the true distance from the pattern to the manifold, so $\epsilon$ bounds the actual off-manifold excursion rather than an artefact of the chosen decomposition; Proposition 10 says the quantity does not depend on which decomposition was computed. The target-pattern construction of §3.6 ends in a projection onto the estimated manifold, and Proposition 9 certifies that the projected pattern passes the on-manifold test exactly.
 
We emphasise what these propositions do not supply. They are geometry, and hold for whatever subspace is supplied as $K$. Whether the manifold estimated from a participant's calibration data is the manifold that constrains stimulation-evoked activity is an empirical question that the supporting literature does not settle: Sadtler et al. (2014) concerns the learnability of decoder mappings, not responses to stimulation. The dimensionality of the human hippocampal manifold has not been measured, and the cited motor-cortex results do not transfer to it. Both are treated as quantities to be estimated per participant, not as known.
 
### 3.3 The multiplicative risk budget
 
A single write must clear several stages. Writing $p_i \in [0,1]$ for a stage-wise success factor, the budget is
$$P(\text{success}) \;=\; \prod_{i=1}^{n} p_i .$$
 
**Proposition 11 (the budget is a probability).** $0 \le \prod_i p_i \le 1$. *(`success_nonneg`, `success_le_one`)*
 
**Proposition 12 (the weakest factor binds).** For every $j$, $\prod_i p_i \le p_j$. *(`success_le_factor`)*
 
Proposition 12 is the only load-bearing structural claim the budget makes, and it is the reason the budget is worth stating at all: no amount of confidence about the other stages can raise the overall figure above the least well supported one (Figure 1a). In the protocol of §5, that factor is the fidelity of an extrapolated MIMO code, and Proposition 12 is what makes a Phase 0 estimate of it a gate rather than a formality.
 
We do not supply numeric values for the factors. The source notes assigned illustrative values and then multiplied them; because the factors are neither measured nor independent, the product of such values is not an effect-size estimate, and reporting one invites exactly the misreading that Proposition 12 is meant to forestall. The budget is used here only through Proposition 12 and through the updating rule of §3.4.
 
For repeated attempts, write $q = 1-p$.
 
**Proposition 13 (first-success decomposition).** For every $p \in \mathbb{R}$ and $n \in \mathbb{N}$,
$$1 - (1-p)^n \;=\; \sum_{k=0}^{n-1} p\,(1-p)^k .$$
*(`one_sub_pow_eq_sum`)*
 
**Proposition 14 (range and monotonicity).** For $p \in [0,1]$: $0 \le 1-(1-p)^n \le 1$, and $m \le n$ implies $1-(1-p)^m \le 1-(1-p)^n$. *(`one_sub_pow_mem_Icc`, `one_sub_pow_mono`)*
 
Proposition 13 identifies the repeated-attempt expression as the sum of first-success probabilities term by term. That identification is algebraic; it coincides with the probability of at least one success only when attempts are independent. Successive injections share electrodes, brain state and tissue response, so independence does not hold and the expression is an upper bound on what repeated attempts buy. This is stated as a limitation, not proved.
 
### 3.4 Converting a prior into a posterior
 
The protocol's purpose is to replace the weakest factor of the budget with a measurement. Under a Beta$(\alpha,\beta)$ prior with $k$ successes in $n$ trials, the posterior mean is $(\alpha+k)/(\alpha+\beta+n)$. Parametrising by a prior mean $\pi$ and an equivalent prior sample size $N$ via $\alpha = \pi N$, $\beta = (1-\pi)N$:
 
**Proposition 15 (reparametrisation).**
$$\frac{\pi N + k}{\pi N + (1-\pi)N + n} \;=\; \frac{\pi N + k}{N + n}.$$
*(`posterior_mean_reparam`)*
 
**Proposition 16 (convex combination).** For $N, n > 0$,
$$\frac{\pi N + k}{N+n} \;=\; \frac{N}{N+n}\,\pi \;+\; \frac{n}{N+n}\cdot\frac{k}{n},$$
and the two weights sum to one. *(`posterior_mean_convex`, `posterior_weights_sum`)*
 
**Proposition 17 (the posterior cannot overshoot the data).** For $N, n > 0$, if $\pi \le k/n$ then
$$\pi \;\le\; \frac{\pi N + k}{N+n} \;\le\; \frac{k}{n}.$$
*(`posterior_mean_between`)*
 
Proposition 17 is the property that licenses reading a Phase 0 result as evidence rather than as a free parameter. Whatever prior is pre-registered, the posterior mean lies between it and the observed rate; a favourable prior cannot carry the posterior past what was measured, and a small sample cannot carry it far from the prior (Figure 1b). Proposition 16 makes the exchange rate explicit: $N$ is the number of observations the prior is worth. Pre-registering $N$ is therefore pre-registering how much the experiment is allowed to move the estimate, and that is the quantity reviewers should scrutinise.
 
![Risk budget and evidence updating](fig1.png)
 
**Figure 1. The risk budget is bounded by its weakest factor, and evidence updating cannot overshoot the data.**
(a) Budgeted success probability against the weakest of five stage factors, with the remaining four held at 0.95 or 0.80. The dashed line is the weakest factor itself, which Proposition 12 proves is an upper bound on the product.
(b) Beta-binomial posterior mean against the number of participants observed, for a prior mean of 0.50 and an observed success rate of 0.90, at equivalent prior sample sizes N = 5, 10 and 20. Every curve remains between the two dotted lines, as Proposition 17 requires. Both panels are exact evaluations of the formulas verified in the Lean development; neither contains measured or simulated data.
 
### 3.5 The read-during-write corrector
 
Non-stimulating channels decode the evoked population response in real time, and stimulation currents are corrected towards the target pattern between epochs. Two properties of that loop are proved.
 
Model the response affinely: for gain matrix $J \in \mathbb{R}^{m\times n}$, baseline $b \in \mathbb{R}^m$ and current vector $I \in \mathbb{R}^n$,
$$\mathrm{resp}(I)_j \;=\; \sum_{k} J_{jk} I_k + b_j .$$
 
**Proposition 18 (the finite-difference estimate is exact).** For any probe direction $v$ and any $\Delta \ne 0$,
$$\frac{\mathrm{resp}(I + \Delta v)_j - \mathrm{resp}(I)_j}{\Delta} \;=\; \sum_k J_{jk} v_k .$$
*(`fd_directional_exact`)*
 
**Proposition 19 (column form).** Probing stimulation channel $i$ alone returns column $i$:
$$\frac{\mathrm{resp}(I + \Delta\,\mathbf{1}_i)_j - \mathrm{resp}(I)_j}{\Delta} \;=\; J_{ji}.$$
*(`fd_jacobian_column`)*
 
Propositions 18 and 19 are what justify substituting probe pulses for an analytic gradient: under an affine response model the substitution is not an approximation, and the estimate is independent of the probe amplitude. The practical content is the converse. Because exactness holds for *every* nonzero $\Delta$, any systematic dependence of the estimated Jacobian on probe amplitude is direct evidence that the affine model is inadequate over the amplitude range in use (Figure 2b). We make that a reported diagnostic (§5.3) rather than an assumption.
 
Now let $A : E \to F$ be the linearised stimulation-to-response map, $A^{*}$ its adjoint, and $e \in F$ the current response error. The update $I \mapsto I - \eta\,A^{*}e$ changes the error to $e - \eta\,A A^{*} e$.
 
**Proposition 20 (the corrector reduces the error).** If $\eta > 0$ and
$$\eta\,\|A A^{*} e\|^2 \;<\; 2\,\|A^{*} e\|^2$$
then $\|e - \eta\,A A^{*} e\|^2 < \|e\|^2$. *(`closedLoop_error_decrease`)*
 
Proposition 20 makes the step-size condition explicit rather than implicit. The corrector is not unconditionally contractive; it reduces error exactly on the open interval of step sizes the bound defines (Figure 2a), and the bound depends on quantities ($\|A^{*}e\|$, $\|A A^{*} e\|$) that are measurable online. A loop that does not evaluate the bound has no guarantee of improving anything, and may amplify the error. The protocol therefore computes the bound each epoch and clamps $\eta$ to satisfy it.
 
Finally, injection may be gated on detection of a sharp-wave ripple. Writing $g(\text{true}, u) = u$ and $g(\text{false}, u) = 0$:
 
**Proposition 21 (gating is sound).** $g$ returns the proposed update when the gate is open and the zero update when it is shut, and $\|g(s,u)\| \le \|u\|$ for either value of $s$. *(`gatedUpdate_true`, `gatedUpdate_false`, `norm_gatedUpdate_le`)*
 
The norm bound matters because it means the step-size guarantee of Proposition 20 is not disturbed by gating: a gated loop takes either the verified step or no step.
 
![Closed-loop corrector properties](fig2.png)
 
**Figure 2. The closed-loop corrector is guaranteed only inside an explicit step-size bound, and its Jacobian estimate is exact only for an affine response.**
(a) Error after one update, normalised so that ‖e‖ = 1 and ‖A*e‖² = 1, against step size η, for curvature ratios r = ‖AA*e‖² = 1, 2 and 4. Cauchy–Schwarz forces r ≥ 1, so smaller values are unattainable and are not drawn. Each curve returns to 1 at the marked step η = 2/r, which is where the guarantee of Proposition 20 lapses.
(b) Finite-difference gain estimate at zero current, divided by the true gain, against probe amplitude. For an affine response the estimate is exact at every amplitude (Proposition 18); the remaining curves are the reference nonlinearity f(I) = tanh(aI)/a, whose estimate is tanh(aΔ)/(aΔ). Amplitude dependence of the estimate is therefore a direct test of model adequacy. Both panels are exact evaluations of stated formulas; neither contains measured or simulated data.
 
### 3.6 Regularised pattern synthesis
 
A target cortical pattern for a fact the participant does not know is constructed from the retrieval patterns of semantically neighbouring facts the participant does know, by ridge regression. Let $A$ map a weight vector to the corresponding pattern combination, let $c$ be the held-out pattern, and let $\lambda > 0$. The objective is
$$\mathcal{L}(w) \;=\; \|c - A w\|^2 \;+\; \lambda\,\|w\|^2 .$$
 
**Proposition 22 (the normal equation characterises a unique minimiser).** If $\lambda > 0$ and $w$ satisfies
$$A^{*}A\,w \;+\; \lambda\,w \;=\; A^{*}c,$$
then $\mathcal{L}(w) < \mathcal{L}(w')$ for every $w' \ne w$. *(`ridge_normal_eq_unique_min`)*
 
**Proposition 23 (lower bound).** $\mathcal{L}(w) \ge 0$ for $\lambda \ge 0$. *(`ridgeObj_nonneg`)*
 
Proposition 22 is what distinguishes this construction from a heuristic. Given the calibration patterns and a chosen $\lambda$, the weights — and hence the synthesised target pattern — are determined, so the construction is auditable and reproducible from the pre-registered inputs, and the strictness of the inequality means there is no family of equally good alternative weightings to choose among post hoc. The regularisation is not cosmetic: at $\lambda = 0$ uniqueness fails whenever the neighbour patterns are linearly dependent, which is the expected case when neighbours are semantically close.
 
A limitation follows directly from the form of the construction and is not removed by Proposition 22. Because the target is a regularised combination of known neighbours plus an offset, it encodes the target's relational position within the existing representational geometry rather than content specific to the target fact. Forced-choice foils must therefore be drawn from the same neighbourhood, or the test measures gist rather than fact specificity (§5.4).
 
### 3.7 Aggregating the verification statistics
 
Two protocol quantities are maxima over finite families: replay fidelity, the largest similarity between a ripple-window population vector and any target pattern; and interference, the largest drop in retrieval fidelity across previously written items. Let $\iota$ be a finite nonempty index type and $f : \iota \to \mathbb{R}$.
 
**Proposition 24 (the aggregate is well defined and attained).** $f(i) \le \max f$ for every $i$; and there exists $i$ with $\max f = f(i)$. *(`le_maxScore`, `exists_maxScore_eq`)*
 
**Proposition 25 (bounds are inherited).** If $f(i) \le c$ for all $i$ then $\max f \le c$. *(`maxScore_le`)*
 
Combining Proposition 25 with Proposition 2 gives the fact needed to calibrate replay fidelity: it inherits the Cauchy–Schwarz bound, so it too lies in $[-1,1]$. Proposition 24 adds that a reported replay fidelity always corresponds to an identifiable candidate pattern rather than to a supremum attained by nothing.
 
**Proposition 26 (the orthogonality criterion is one comparison).** $\max f < c$ if and only if $f(i) < c$ for every $i$. *(`maxScore_lt_iff`)*
 
Proposition 26 is the formal content of the requirement that a generated pattern be orthogonal to all calibrated templates: the "for all templates" test and the "maximum similarity" test are the same test.
 
For interference, let $\mathrm{pre}, \mathrm{post} : \iota \to \mathbb{R}$ be per-item retrieval fidelities before and after a write, and set $\mathcal{I} = \max_i(\mathrm{pre}(i) - \mathrm{post}(i))$.
 
**Proposition 27 (interference criteria).** $\mathcal{I} \le 0$ if and only if no item's fidelity fell; and for any tolerance $t$, $\mathcal{I} \le t$ if and only if every item's fidelity fell by at most $t$. *(`interference_nonpos_iff`, `interference_le_iff`)*
 
Proposition 27 is why a single interference number can serve as a safety stopping rule: bounding the aggregate is exactly equivalent to bounding every item individually, so the rule cannot pass a set in which one item has degraded badly while others improved.
 
### 3.8 The reinstatement index
 
Cortical reinstatement during retrieval of a written item is quantified against natural retrieval by
$$\beta \;=\; \frac{\operatorname{cov}(c^{\text{written}}, \bar c^{\text{natural}})}{\operatorname{var}(\bar c^{\text{natural}})} .$$
Writing $u$ for the centred natural pattern and $v$ for the centred written pattern, and dropping the common factor that cancels, let $S_{uu} = \sum_i u_i^2$, $S_{uv} = \sum_i u_i v_i$, and let $\mathrm{RSS}(\beta) = \sum_i (v_i - \beta u_i)^2$.
 
**Proposition 28 (quadratic expansion).** $\mathrm{RSS}(\beta) = S_{vv} - 2\beta S_{uv} + \beta^2 S_{uu}$. *(`rss_expand`)*
 
**Proposition 29 (exact excess).** If $S_{uu} > 0$ then for every $\beta$,
$$\mathrm{RSS}(\beta) - \mathrm{RSS}\!\left(\tfrac{S_{uv}}{S_{uu}}\right) \;=\; S_{uu}\left(\beta - \tfrac{S_{uv}}{S_{uu}}\right)^{2}.$$
*(`rss_sub_rss_opt`)*
 
**Proposition 30 (the index is the least-squares slope).** If $S_{uu} > 0$ then $S_{uv}/S_{uu}$ is the unique minimiser of $\mathrm{RSS}$; and it equals one exactly when $S_{uv} = S_{uu}$. *(`reinstatement_is_argmin`, `reinstatement_eq_one_iff`)*
 
Proposition 30 fixes the interpretation of the reinstatement index, which is otherwise ambiguous between several plausible readings. It is the slope that best explains the written-retrieval pattern as a rescaling of the natural-retrieval pattern; a value of one means the written pattern is explained by the natural pattern at unit gain. Proposition 29 quantifies how much worse any other slope is, which is what a confidence interval on $\beta$ is implicitly reporting. Note what the index is not: it is not a correlation, it is not bounded, and a large value indicates a steep slope rather than a close match. Reporting $\beta$ without the residual error is therefore uninformative, and the protocol reports both.
 
---
 
## 4. Empirical premises
 
The protocol rests on the following findings. Each is stated at the strength its source supports; claims about species, modality and construct are kept explicit because the gaps between them are the substance of §1.1.
 
**4.1 Hippocampal architecture.** CA3 contains extensive recurrent collaterals forming an autoassociative network capable of pattern completion from partial cues (Le Duigou et al., 2014). Hippocampal indexing theory holds that the hippocampus stores sparse index codes that reinstate distributed cortical representations on reactivation (Teyler & Rudy, 2007).
 
*What follows for the protocol.* If CA3 completes patterns from partial cues, a write need not install an entire ensemble; a seed occupying a distinct basin of attraction may suffice. *What does not follow.* The minimum viable seed fraction in human CA3 under electrical writing has not been measured. It is an open quantity, and the protocol does not assume a value for it.
 
**4.2 Replay and sharp-wave ripples.** Sharp-wave ripples are the most synchronous population pattern in the mammalian brain and serve as a biomarker for episodic memory processes (Buzsáki, 2015). In humans, ripple rate rises before recall events and ripple-coupled reinstatement of cortical representations occurs during free recall (Norman et al., 2019), and ripples drive cortical spiking reinstatement during retrieval (Vaz et al., 2019). Optogenetic prolongation of spontaneously occurring ripples — but not random ripple induction — improves performance during maze learning in rats (Fernández-Ruiz et al., 2019). Awake ripple content selectively predicts which experiences are subsequently replayed during sleep (Yang et al., 2024), and closed-loop ripple boosting during sleep enhances ensemble reactivation across hippocampus and prefrontal cortex (Robinson et al., 2026). Replay and ripples are dissociable: replay can occur without ripples, with ripples selectively tagging a subset (Widloski & Foster, 2025). Community criteria exist for ripple detection and for differentiating ripples from other fast oscillations (Liu et al., 2022).
 
*What follows.* The appearance of written content in spontaneous ripple replay is a neural signature of hippocampal incorporation, and its absence after the expected consolidation window is a signature of failure. *What does not follow.* The rodent ripple band does not transfer: human cortical ripples are reported near 90 Hz (Dickey et al., 2022), so any human ripple trigger requires a re-centred, participant-calibrated band validated against annotated events before use.
 
**4.3 Oscillatory timing.** Place-cell spike timing advances systematically relative to the theta rhythm across a place field (O'Keefe & Recce, 1993), and population-level precession compresses behavioural sequences into single theta cycles (Skaggs et al., 1996). Phase precession is present in human medial temporal lobe during memory encoding and retrieval, where its strength predicts memory success independently of firing rate (Qasim et al., 2021).
 
*What follows.* Phase-locking injection to theta is a substantive design choice rather than a cosmetic one, because precession is the mechanism that brings sequential representations into a spike-timing-dependent plasticity window. *What does not follow.* The compression is not unbounded. Events separated by roughly a second of behaviour remain separated by tens to low hundreds of milliseconds within a cycle, so second-scale sequences require several theta cycles rather than one. Human hippocampal theta is also slower, multi-peaked and less prevalent than rodent theta, with reported components near 3 Hz and 8 Hz (Goyal et al., 2020); the band and its availability are therefore per-participant calibration outputs and an inclusion criterion, not fixed parameters.
 
**4.4 Plasticity capture.** Long-term memory requires protein-synthesis-dependent synaptic modification. Synaptic tagging and capture creates a time-limited window in which plasticity-related proteins must reach tagged synapses for a trace to stabilise (Frey & Morris, 1997). Under strong-before-weak conditions, late associativity extends the window in ex vivo rat hippocampal slices, with the source noting that tags last a shorter time in vivo (Chong et al., 2025).
 
*What follows.* Because no behaviourally salient event accompanies an artificial injection, delivery of plasticity-related proteins is not guaranteed by endogenous neuromodulation; some neuromodulatory engagement or reward pairing is a design requirement. *What does not follow.* That a specific non-pharmacological substitute is adequate in humans. This has not been tested and is a gate in §5.
 
**4.5 Schema-accelerated consolidation.** After extensive training on a hippocampus-dependent paired-associate task, rats learned new pairs in a single trial and their retrieval became insensitive to hippocampal lesions as early as 48 hours after learning (Tse et al., 2007), accompanied by rapid neocortical transcriptional up-regulation at encoding when a schema is present (Tse et al., 2011).
 
*What follows.* Schema congruence is an empirically supported acceleration of the default weeks-scale systems-consolidation timeline to a 48-hour timescale in that preparation. *What does not follow.* A specific fold speedup, or that the same acceleration holds under artificial writing in humans; §5 treats multi-region injection versus hippocampal-only injection as a test of acceleration rather than as an established necessity.
 
**4.6 Stimulation biophysics.** Microstimulation is not cell-type selective and recruits excitatory and inhibitory neurons through direct, antidromic and polysynaptic routes with waveform- and frequency-dependent activation patterns (Hughes et al., 2026); it directly activates sparse, distributed populations rather than a contiguous volume (Histed et al., 2009). Charge-balanced biphasic pulses at physiologic currents are required to respect chronic safety limits (Hughes et al., 2026). Theta-burst microstimulation of the human entorhinal area with microelectrodes at physiologic-level currents improved memory specificity without detectable harm (Titiz et al., 2017), whereas 50 Hz macrostimulation of hippocampus and entorhinal region impaired memory (Jacobs et al., 2016). Contemporary high-density and flexible arrays — wireless subdural arrays with 65,536 electrodes (Jung et al., 2025), minimally invasive high-density cortical arrays supporting combined decoding and stimulation (Hettick et al., 2025) and ultra-high-density probes (Ye et al., 2025) — lower per-channel charge requirements and improve spatial selectivity.
 
*What follows.* The engineering problem for content specificity is to approximate the spatiotemporal structure of natural input rather than to override it, and the parameter regime matters more than the existence of a stimulation capability. *What does not follow.* That any particular geometry achieves per-microcircuit selectivity in human hippocampus. Device specifications are not asserted here beyond what the cited reports state.
 
**4.7 What is not established.** We are aware of no published demonstration that electrical stimulation can write specified, novel content into human hippocampus. The engram-writing precedents are rodent, optogenetic, and for the false-memory result dentate-gyrus; the human prosthesis result is facilitation of a participant's own CA1/CA3 codes. The protocol below is therefore designed as a test of whether writing is possible, with controls capable of detecting impairment, and not as an implementation of a capability presumed to exist.
 
---
 
## 5. Protocol specification
 
The specification below is a design, not a result. Its distinguishing feature is that each decision rule is tied to a proposition from §3, so that the rule's soundness is separable from the experiment's outcome.
 
### 5.1 Structure
 
The protocol proceeds in gated phases. No phase begins until the preceding gate is met, and the gates are ordered so that the factor identified by Proposition 12 as binding is measured first.
 
**Phase 0 — extrapolation validation.** Fit the MIMO model on naturally encoded material, then test it on held-out content by generating predicted codes and comparing evoked responses to recorded natural responses. This phase produces the first direct estimate of code fidelity under extrapolation, which Proposition 12 identifies as the bound on the whole budget. Phase 0 is a gate: a failure here terminates, because by Proposition 12 no downstream performance can exceed it.
 
**Phase 1 — calibration.** Estimate, per participant: the manifold subspace $K$; the theta band and its availability (§4.3); the ripple band against annotated events (§4.2); the null distribution of the similarity statistic (§5.4); and the neighbour patterns and $\lambda$ for §3.6.
 
**Phase 2 — pattern generation.** Synthesise the target pattern by the construction of §3.6 and project onto $K$. By Proposition 9 the projected pattern passes the on-manifold test exactly; by Proposition 26 the orthogonality criterion is checked as a single comparison against the null-calibrated threshold.
 
**Phase 3 — injection.** Deliver charge-balanced biphasic patterned microstimulation, theta-phase-locked with the phase pre-registered, in epochs triggered only when the participant-specific theta criterion is met, with closed-loop correction per §3.5 and the step size clamped to satisfy Proposition 20.
 
**Phase 4 — verification.** Assess behaviour and neural signatures at pre-registered intervals, with interference monitoring per Proposition 27 at each timepoint.
 
### 5.2 Baselines that establish non-pre-existence
 
Because the claim at stake is that a representation did not exist and then did, the pre-injection baseline carries as much evidential weight as the post-injection test. Before injection, both behavioural performance on the target material and the neural similarity of target-cue-evoked activity to all calibrated templates are recorded. The neural baseline is evaluated against the participant-specific null distribution of §5.4, not against a fixed cut: population vectors with non-negative rates have a positive baseline cosine similarity, so a low absolute threshold does not demonstrate absence.
 
### 5.3 Closed-loop operation and its diagnostic
 
Each epoch, the corrector estimates the Jacobian by probe pulses (Propositions 18–19), computes $\|A^{*}e\|$ and $\|A A^{*}e\|$, and sets $\eta$ to satisfy the bound of Proposition 20. Two diagnostics are reported whether or not the primary outcome succeeds:
 
1. **Affinity check.** Because Proposition 18 holds for every nonzero probe amplitude, the estimated Jacobian must not depend on $\Delta$. Probe amplitudes are varied within the safe range and the dependence reported. Systematic dependence falsifies the affine model over that range and invalidates the corrector's guarantee, independently of any behavioural result.
2. **Step-bound occupancy.** The fraction of epochs in which the unclamped step would have violated Proposition 20's bound. A high fraction indicates the loop is operating where it has no guarantee.
 
### 5.4 Threshold calibration
 
No fixed numeric cut is pre-registered for any similarity statistic. For each statistic and each participant, the reference distribution is obtained from label-shuffled and time-shifted events drawn from that participant's own data, and the operating threshold is a pre-registered percentile of that distribution. This replaces the fixed cuts that appeared in the source notes, for a reason that Proposition 2 makes precise: the statistic is bounded in $[-1,1]$, but its null distribution under non-negative population vectors is not centred at zero, so the informative quantity is the position of an observed value within the participant's own null, not its absolute magnitude.
 
### 5.5 Controls
 
Within-participant crossover with three arms: the target injection; a sham arm receiving cue exposure with sub-threshold stimulation at identical timing and reward pairing; and a random-pattern arm receiving manifold-constrained patterns carrying no target content. Naturally learned material serves as a positive control for the content decoder. The sham and random arms are required to detect impairment as well as facilitation, given §1.1's fourth constraint. Item-to-arm assignment is counterbalanced.
 
### 5.6 Decision rules
 
The primary claim is rejected unless all pre-registered signatures are observed: above-chance behavioural performance against a baseline established as in §5.2; retrieval-pattern fidelity exceeding the participant's null-calibrated threshold; and target content in spontaneous ripple replay above the pre-injection reference, scored under Liu et al. (2022) detection criteria. Sham and random arms must remain at their null references on all signatures. Interference must satisfy the pre-registered tolerance by Proposition 27.
 
A result on no signature falsifies the claim for the tested regime. A partial result triggers Beta-binomial updating per §3.4 with the pre-registered equivalent prior sample size $N$, and is reported as a credible interval rather than forced into a binary verdict. Proposition 17 guarantees that this reporting cannot overstate the evidence: the posterior mean lies between the pre-registered prior mean and the observed rate.
 
### 5.7 Species and geometry
 
Because the engram-writing precedent is rodent and optogenetic while the target is human and electrical (§4.7), a non-human primate stage at electrode geometries compatible with human depth recording is a prerequisite rather than an optional intermediate. Large-scale primate hippocampal recording is now feasible at clinically relevant scales (Trautmann et al., 2025), as is chronic multimodal modulation with multifunctional fibres (Garwood et al., 2023). Electrode specifications are not asserted here; they are to be taken from manufacturer specifications and a primary safety series at protocol registration.
 
---
 
## 6. Limitations
 
**6.1 What verification does and does not cover.** The Lean development establishes that the protocol's quantities have the properties the protocol relies on. It establishes nothing about neurobiology. A verified corrector can drive a physiologically meaningless pattern; a verified fidelity measure can be high for a response that reflects stimulation artefact rather than content. Formal verification removes specification error, which is one failure mode among several.
 
**6.2 Model adequacy is assumed, not proved.** Propositions 18–20 hold for an affine response model and a linearised stimulation-to-response map. Neural responses to stimulation are not affine in general. §5.3 therefore makes model adequacy a measured and reported diagnostic rather than an assumption, but the diagnostic can only detect failure over the amplitude range probed.
 
**6.3 Manifold transfer is untested.** As stated in §3.2, the supporting evidence for manifold constraints concerns decoder learnability, not stimulation-evoked activity, and human hippocampal manifold dimensionality is unmeasured. If injected patterns confined to a calibration-estimated manifold do not in fact engage the constraining manifold, Propositions 7–10 remain true and the design rationale fails anyway.
 
**6.4 Independence does not hold.** The repeated-attempt expression of Proposition 13 is an algebraic identity, and equals a probability of at least one success only under independence, which successive injections violate. Likewise the budget's factors are not independent, which is one reason no product of assigned values is reported.
 
**6.5 Relational versus fact-specific content.** By the construction of §3.6, the synthesised cortical target encodes relational position within existing representational geometry. Proposition 22 guarantees uniqueness of the weights, not specificity of the content. Foils drawn from the same neighbourhood are required, and even then a positive result is evidence of relational placement before it is evidence of fact-specific writing.
 
**6.6 Verification cannot resolve the verification gap.** Behavioural readouts remain compatible with response bias. The convergent-evidence design of §5.6 mitigates but does not eliminate this, and the strongest available neural signature — incorporation into spontaneous ripple replay — depends on ripple detection criteria whose human parameters are themselves calibration outputs.
 
**6.7 Scope of the citation check.** Each cited work was verified to resolve at Crossref to the work named, with first author, year and title in agreement, and checked for retraction and correction notices. This check establishes that the citations point to real and correctly identified papers. One cited work carries a publisher correction notice (Widloski & Foster, 2025; Author Correction, https://doi.org/10.1038/s41467-026-72252-8); no numeric value from that work is reported here. Three citations present in the source notes were removed because the identifiers and bibliographic lookups resolved to different papers, and the claims they supported were removed with them. The check does not establish that each paper says what is attributed to it; attributions were made from the cited reports but the check itself does not read them.
 
---
 
## 7. Ethical considerations
 
Interventions that aim to create or modify memory engage concerns beyond those of standard neurostimulation research: authenticity of recalled content, identity and narrative continuity, and the status of consent given by a participant whose memory may be altered by the procedure to which they consented (Goering et al., 2021). Three protocol features follow directly.
 
First, the interference monitoring of §5.6 is a safety rule, not an outcome measure: Proposition 27 makes bounding the aggregate equivalent to bounding every previously written and naturally learned probe item individually, so degradation of existing memory halts the protocol rather than being traded against a positive primary outcome.
 
Second, because the participants are people undergoing intracranial monitoring for clinical reasons, the research intervention must not compete with clinical purpose, and withdrawal must remain available without affecting clinical care.
 
Third, the asymmetry between writing and verifying deserves explicit statement to participants: the protocol can inject a pattern with more confidence than it can establish what, if anything, the participant then remembers. Consent materials should state the verification gap (§6.6) rather than only the intended capability.
 
---
 
## 8. Methods: the formal development
 
**Toolchain.** All proofs were checked with Lean 4 version 4.33.0 (de Moura & Ullrich, 2021) against mathlib at the `v4.33.0` release tag (The mathlib Community, 2020). Both are pinned; the development compiles against that exact pair.
 
**Verification conditions.** The development contains no `sorry` placeholder and introduces no axiom beyond those of mathlib's ambient logic (propositional extensionality, quotient soundness, and choice). Every proposition in §3 corresponds to a named theorem, listed in Table 1. The statements are given over abstract real inner product spaces and finite index types rather than over concrete coordinates, so they hold for any channel count and any subspace supplied as the manifold estimate.
 
**What is and is not formalised.** Formalised: the definitions and algebraic and order-theoretic properties of the functionals in §3. Not formalised, and not claimed: any probabilistic semantics for the risk budget beyond the algebra of products and the Beta-binomial posterior mean; any claim that neural responses are affine; any biological claim whatever. Where a protocol step rests on an unformalised assumption, §3 names the assumption at that step.
 
**Table 1 — Correspondence between propositions and Lean theorems.**
 
| § | Proposition | Lean module | Theorem |
|---|---|---|---|
| 3.1 | 1 | `BCI.Similarity` | `cosSim_comm` |
| 3.1 | 2 | `BCI.Similarity` | `abs_cosSim_le_one` |
| 3.1 | 3 | `BCI.Similarity` | `cosSim_self` |
| 3.1 | 4 | `BCI.Similarity` | `cosSim_smul_left`, `cosSim_smul_right` |
| 3.1 | 5 | `BCI.Similarity` | `loopError_mem_Icc`, `loopError_eq_zero_iff` |
| 3.1 | 6 | `BCI.Similarity` | `rsaDissim_mem_Icc`, `rsaDissim_comm`, `rsaDissim_self` |
| 3.2 | 7 | `BCI.Manifold` | `norm_sq_decomp` |
| 3.2 | 8 | `BCI.Manifold` | `norm_residual_le` |
| 3.2 | 9 | `BCI.Manifold` | `mem_iff_residual_eq_zero` |
| 3.2 | 10 | `BCI.Manifold` | `residual_unique` |
| 3.3 | 11 | `BCI.RiskBudget` | `RiskBudget.success_nonneg`, `RiskBudget.success_le_one` |
| 3.3 | 12 | `BCI.RiskBudget` | `RiskBudget.success_le_factor` |
| 3.3 | 13 | `BCI.RiskBudget` | `one_sub_pow_eq_sum` |
| 3.3 | 14 | `BCI.RiskBudget` | `one_sub_pow_mem_Icc`, `one_sub_pow_mono` |
| 3.4 | 15 | `BCI.Bayes` | `posterior_mean_reparam` |
| 3.4 | 16 | `BCI.Bayes` | `posterior_mean_convex`, `posterior_weights_sum` |
| 3.4 | 17 | `BCI.Bayes` | `posterior_mean_between` |
| 3.5 | 18 | `BCI.ClosedLoop` | `fd_directional_exact` |
| 3.5 | 19 | `BCI.ClosedLoop` | `fd_jacobian_column` |
| 3.5 | 20 | `BCI.ClosedLoop` | `closedLoop_error_decrease` |
| 3.5 | 21 | `BCI.ClosedLoop` | `gatedUpdate_true`, `gatedUpdate_false`, `norm_gatedUpdate_le` |
| 3.6 | 22 | `BCI.Ridge` | `ridge_normal_eq_unique_min` |
| 3.6 | 23 | `BCI.Ridge` | `ridgeObj_nonneg` |
| 3.7 | 24 | `BCI.Aggregation` | `le_maxScore`, `exists_maxScore_eq` |
| 3.7 | 25 | `BCI.Aggregation` | `maxScore_le` |
| 3.7 | 26 | `BCI.Aggregation` | `maxScore_lt_iff` |
| 3.7 | 27 | `BCI.Aggregation` | `interference_nonpos_iff`, `interference_le_iff` |
| 3.8 | 28 | `BCI.Reinstatement` | `rss_expand` |
| 3.8 | 29 | `BCI.Reinstatement` | `rss_sub_rss_opt` |
| 3.8 | 30 | `BCI.Reinstatement` | `reinstatement_is_argmin`, `reinstatement_eq_one_iff` |
 
**Citation verification.** Reference entries were extracted from the source notes and each digital object identifier resolved against the Crossref REST API, comparing the registry's title, first author and year with the reference as written; entries lacking an identifier were resolved by bibliographic lookup and accepted only on agreement of title and first author. Retraction, correction and expression-of-concern notices were queried for each record. Scope and limits of this check are stated in §6.7.
 
---
 
## 9. Data and code availability
 
The Lean development accompanying this article comprises eight modules (`BCI.Similarity`, `BCI.Manifold`, `BCI.RiskBudget`, `BCI.Bayes`, `BCI.ClosedLoop`, `BCI.Ridge`, `BCI.Reinstatement`, `BCI.Aggregation`) together with the toolchain pin. No empirical data were collected for this article; the figures are computed from the verified formulas and contain no measured or simulated neural data.
 
---
 
## References
 
Every entry below resolved at Crossref to the work cited, with first author, year and title in agreement; none carries a retraction notice.
 
- Berger et al. (2011). A cortical neural prosthesis for restoring and enhancing memory. *Journal of Neural Engineering*. https://doi.org/10.1088/1741-2560/8/4/046017
- Buzsáki (2015). Hippocampal sharp wave‐ripple: A cognitive biomarker for episodic memory and planning. *Hippocampus*. https://doi.org/10.1002/hipo.22488
- Chong et al. (2025). Beyond boundaries: extended temporal flexibility in synaptic tagging and capture. *Communications Biology*. https://doi.org/10.1038/s42003-025-07998-w
- de Moura & Ullrich (2021). The Lean 4 Theorem Prover and Programming Language. *Lecture Notes in Computer Science*. https://doi.org/10.1007/978-3-030-79876-5_37
- Deadwyler et al. (2017). A cognitive prosthesis for memory facilitation by closed-loop functional ensemble stimulation of hippocampal neurons in primate brain. *Experimental Neurology*. https://doi.org/10.1016/j.expneurol.2016.05.031
- Dewan et al. (2019). Estimating the global incidence of traumatic brain injury. *Journal of Neurosurgery*. https://doi.org/10.3171/2017.10.JNS17352
- Dickey et al. (2022). Cortical Ripples during NREM Sleep and Waking in Humans. *The Journal of Neuroscience*. https://doi.org/10.1523/JNEUROSCI.0742-22.2022
- Ezzyat et al. (2018). Closed-loop stimulation of temporal cortex rescues functional networks and improves memory. *Nature Communications*. https://doi.org/10.1038/s41467-017-02753-0
- Fernández-Ruiz et al. (2019). Long-duration hippocampal sharp wave ripples improve memory. *Science*. https://doi.org/10.1126/science.aax0758
- Frey & Morris (1997). Synaptic tagging and long-term potentiation. *Nature*. https://doi.org/10.1038/385533a0
- Gallego et al. (2017). Neural Manifolds for the Control of Movement. *Neuron*. https://doi.org/10.1016/j.neuron.2017.05.025
- Gallego et al. (2020). Long-term stability of cortical population dynamics underlying consistent behavior. *Nature Neuroscience*. https://doi.org/10.1038/s41593-019-0555-4
- Garwood et al. (2023). Multifunctional fibers enable modulation of cortical and deep brain activity during cognitive behavior in macaques. *Science Advances*. https://doi.org/10.1126/sciadv.adh0974
- Geva-Sagiv et al. (2023). Augmenting hippocampal–prefrontal neuronal synchrony during sleep enhances memory consolidation in humans. *Nature Neuroscience*. https://doi.org/10.1038/s41593-023-01324-5
- Goering et al. (2021). Recommendations for Responsible Development and Application of Neurotechnologies. *Neuroethics*. https://doi.org/10.1007/s12152-021-09468-6
- Goyal et al. (2020). Functionally distinct high and low theta oscillations in the human hippocampus. *Nature Communications*. https://doi.org/10.1038/s41467-020-15670-6
- Hampson et al. (2013). Facilitation of memory encoding in primate hippocampus by a neuroprosthesis that promotes task-specific neural firing. *Journal of Neural Engineering*. https://doi.org/10.1088/1741-2560/10/6/066013
- Hampson et al. (2018). Developing a hippocampal neural prosthetic to facilitate human memory encoding and recall. *Journal of Neural Engineering*. https://doi.org/10.1088/1741-2552/aaaed7
- Han et al. (2007). Neuronal Competition and Selection During Memory Formation. *Science*. https://doi.org/10.1126/science.1139438
- Hettick et al. (2025). Minimally invasive implantation of scalable high-density cortical microelectrode arrays for multimodal neural decoding and stimulation. *Nature Biomedical Engineering*. https://doi.org/10.1038/s41551-025-01501-w
- Histed et al. (2009). Direct Activation of Sparse, Distributed Populations of Cortical Neurons by Electrical Microstimulation. *Neuron*. https://doi.org/10.1016/j.neuron.2009.07.016
- Hughes et al. (2026). Neural mechanisms underlying intracortical microstimulation for sensory restoration. *Nature Biomedical Engineering*. https://doi.org/10.1038/s41551-025-01583-6
- Jacobs et al. (2016). Direct Electrical Stimulation of the Human Entorhinal Region and Hippocampus Impairs Memory. *Neuron*. https://doi.org/10.1016/j.neuron.2016.10.062
- Jun et al. (2019). Direct Stimulation of Human Hippocampus During Verbal Associative Encoding Enhances Subsequent Memory Recollection. *Frontiers in Human Neuroscience*. https://doi.org/10.3389/fnhum.2019.00023
- Jung et al. (2025). A wireless subdural-contained brain–computer interface with 65,536 electrodes and 1,024 channels. *Nature Electronics*. https://doi.org/10.1038/s41928-025-01509-9
- Le Duigou et al. (2014). Recurrent synapses and circuits in the CA3 region of the hippocampus: an associative network. *Frontiers in Cellular Neuroscience*. https://doi.org/10.3389/fncel.2013.00262
- Liu et al. (2012). Optogenetic stimulation of a hippocampal engram activates fear memory recall. *Nature*. https://doi.org/10.1038/nature11028
- Liu et al. (2022). A consensus statement on detection of hippocampal sharp wave ripples and differentiation from other fast oscillations. *Nature Communications*. https://doi.org/10.1038/s41467-022-33536-x
- Mankin et al. (2021). Stimulation of the right entorhinal white matter enhances visual memory encoding in humans. *Brain Stimulation*. https://doi.org/10.1016/j.brs.2020.11.015
- Mocle et al. (2024). Excitability mediates allocation of pre-configured ensembles to a hippocampal engram supporting contextual conditioned threat in mice. *Neuron*. https://doi.org/10.1016/j.neuron.2024.02.007
- Nichols et al. (2022). Estimation of the global prevalence of dementia in 2019 and forecasted prevalence in 2050: an analysis for the Global Burden of Disease Study 2019. *The Lancet Public Health*. https://doi.org/10.1016/S2468-2667(21)00249-8
- Nili et al. (2014). A Toolbox for Representational Similarity Analysis. *PLoS Computational Biology*. https://doi.org/10.1371/journal.pcbi.1003553
- Norman et al. (2019). Hippocampal sharp-wave ripples linked to visual episodic recollection in humans. *Science*. https://doi.org/10.1126/science.aax1030
- O'Keefe & Recce (1993). Phase relationship between hippocampal place units and the EEG theta rhythm. *Hippocampus*. https://doi.org/10.1002/hipo.450030307
- Ohkawa et al. (2015). Artificial Association of Pre-stored Information to Generate a Qualitatively New Memory. *Cell Reports*. https://doi.org/10.1016/j.celrep.2015.03.017
- Park et al. (2024). Comparing behaviours induced by natural memory retrieval and optogenetic reactivation of an engram ensemble in mice. *Philosophical Transactions of the Royal Society B: Biological Sciences*. https://doi.org/10.1098/rstb.2023.0227
- Qasim et al. (2021). Phase precession in the human hippocampus and entorhinal cortex. *Cell*. https://doi.org/10.1016/j.cell.2021.04.017
- Ramirez et al. (2013). Creating a False Memory in the Hippocampus. *Science*. https://doi.org/10.1126/science.1239073
- Robinson et al. (2026). Large sharp-wave ripples promote hippocampo-cortical memory reactivation and consolidation during sleep. *Neuron*. https://doi.org/10.1016/j.neuron.2025.10.003
- Roeder et al. (2024). Developing a hippocampal neural prosthetic to facilitate human memory encoding and recall of stimulus features and categories. *Frontiers in Computational Neuroscience*. https://doi.org/10.3389/fncom.2024.1263311
- Ryan et al. (2015). Engram cells retain memory under retrograde amnesia. *Science*. https://doi.org/10.1126/science.aaa5542
- Sadtler et al. (2014). Neural constraints on learning. *Nature*. https://doi.org/10.1038/nature13665
- She et al. (2025). Distributed Temporal Coding of Visual Memory Categories in Human Hippocampal Neurons Revealed by an Interpretable Decoding Model. *Advanced Science*. https://doi.org/10.1002/advs.202502047
- Skaggs et al. (1996). Theta phase precession in hippocampal neuronal populations and the compression of temporal sequences. *Hippocampus*. https://doi.org/10.1002/(sici)1098-1063(1996)6:2<149::aid-hipo6>3.0.co;2-k
- Song et al. (2007). Nonlinear Dynamic Modeling of Spike Train Transformations for Hippocampal-Cortical Prostheses. *IEEE Transactions on Biomedical Engineering*. https://doi.org/10.1109/tbme.2007.891948
- Song et al. (2009). Nonlinear modeling of neural population dynamics for hippocampal prostheses. *Neural Networks*. https://doi.org/10.1016/j.neunet.2009.05.004
- Suthana et al. (2012). Memory Enhancement and Deep-Brain Stimulation of the Entorhinal Area. *New England Journal of Medicine*. https://doi.org/10.1056/NEJMoa1107212
- Teyler & Rudy (2007). The hippocampal indexing theory and episodic memory: Updating the index. *Hippocampus*. https://doi.org/10.1002/hipo.20350
- The mathlib Community (2020). The lean mathematical library. *Proceedings of the 9th ACM SIGPLAN International Conference on Certified Programs and Proofs*. https://doi.org/10.1145/3372885.3373824
- Titiz et al. (2017). Theta-burst microstimulation in the human entorhinal area improves memory specificity. *eLife*. https://doi.org/10.7554/eLife.29515
- Trautmann et al. (2025). Large-scale high-density brain-wide neural recording in nonhuman primates. *Nature Neuroscience*. https://doi.org/10.1038/s41593-025-01976-5
- Tse et al. (2007). Schemas and Memory Consolidation. *Science*. https://doi.org/10.1126/science.1135935
- Tse et al. (2011). Schema-Dependent Gene Activation and Memory Encoding in Neocortex. *Science*. https://doi.org/10.1126/science.1205274
- Vaz et al. (2019). Coupled ripple oscillations between the medial temporal lobe and neocortex retrieve human memory. *Science*. https://doi.org/10.1126/science.aau8956
- Vetere et al. (2019). Memory formation in the absence of experience. *Nature Neuroscience*. https://doi.org/10.1038/s41593-019-0389-0
- Widloski & Foster (2025). Replay without sharp wave ripples in a spatial memory task. *Nature Communications*. https://doi.org/10.1038/s41467-025-65181-5
- Williamson et al. (2024). Learning-associated astrocyte ensembles regulate memory recall. *Nature*. https://doi.org/10.1038/s41586-024-08170-w
- Yang et al. (2024). Selection of experience for memory by hippocampal sharp wave ripples. *Science*. https://doi.org/10.1126/science.adk8261
- Ye et al. (2025). Ultra-high-density Neuropixels probes improve detection and identification in neuronal recordings. *Neuron*. https://doi.org/10.1016/j.neuron.2025.08.030
 
