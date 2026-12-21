# Living research plan

[Русская версия](../ru/research-plan.md) · Public plan; update it in each
research-facing pull request. Keep at least one concrete **next step** and two
viable alternatives. This is a decision aid, not a promise of positive results.

## Current evidence and limitations (2026-12-21)

- The first slice runs WLS, GLS and Huber on redundant linear FLOW12 data.
- The quickstart's fixed-method leaders differ across the three synthetic
  scenarios. The conservative controller matches the normal/correlation
  leaders but is worse than the best fixed method for isolated impulses.
- The theorem T1 covers only a known-parameter, full-rank linear model.
  Synthetic reference-error vectors are not a real calibration source.
- No real system, fault labels, nonlinear constraints, credible intervals or
  industrial connector have been validated by this repository.

## Next PR: identification and honest holdouts

**Research question:** Can an observable selector beat a strong method chosen
on training sessions, without using test truth or compromising clean operation?

1. Add predeclared training, validation and test sessions with independent seeds;
   retain at least one fault intensity and one topology outside training.
2. Compare the conservative rule, fixed WLS, the best fixed method selected on
   training, and a per-window oracle clearly labelled *unattainable*.
3. Vary calibration count `n`, repeats `T`, outlier probability and amplitude;
   report per-scenario RMSE, coverage and selection frequency, with session-level
   uncertainty rather than treating windows as independent sessions.
4. Examine why the current impulse rule switches only in some windows and
   record failures and negative results. Freeze thresholds before final test.

**Done when:** one command builds split manifests, an audit trace and a report
that a reviewer can recompute; no truth/label field crosses into the selector.

## Alternatives if evidence changes the order

| Alternative | Trigger | Research value |
|---|---|---|
| Calibration without direct error samples | No reference instrument or trusted historical error vectors | Define identifiable residual-based or repeated-reference calibration and state its assumptions; avoid claiming raw readings reveal individual errors |
| Physics-model mismatch and abstention | Fault patterns cannot be distinguished from an unmodeled balance term | Add an explicit competing physical model, alerts and costs of incorrect correction |
| Nonlinear model contract and solver | A realistic case needs nonlinear constraints before policy gains are convincing | Specify Jacobians, initialization, local optimum reporting and constraint tolerances |
| Independent data source | Supervisors provide a digital twin or accessible measured archive | Map its units, timestamps and calibration provenance; keep synthetic and real results separate |

## Later research and release gates

- Robust estimator theory: state assumptions, derive influence and asymptotic
  variance where justified, and treat breakdown and uncertainty intervals
  separately. Link each theorem to the implementation/version it describes.
- Expanded method families and fault scenarios, adaptive decisions with an
  explicit `ABSTAIN`, runtime and failure-cost evaluation.
- Real system or credible twin; compare against IDAES-style model workflows
  and simple open WLS baselines on equivalent models and data.
- Publish articles from frozen experiment manifests; revise dissertation claims
  when independent tests or committee feedback contradict the proposal.

## Feedback log and privacy boundary

For each defense, supervisor review or external test, append the date, exact
objection, evidence requested, decision, owner and linked PR. Reorder this plan
in the same PR that changes the design. Put confidential facility data,
personal feedback and unpublished manuscript drafts in a **separate private
repository**, not in this public Git history. `local-notes/` is ignored for
temporary personal notes only; removing a committed file later does not remove
it from Git history.

| Date | Input | Decision | Link |
|---|---|---|---|
| 2026-12-21 | Initial architecture and synthetic evidence review | Start with a tested linear slice; make identification with held-out sessions the next research PR | Initial foundation PR |
