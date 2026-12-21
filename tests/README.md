# Test and reproducibility guide

[Русская версия](README.ru.md)

Run `python -m unittest discover -s tests -v`. The tests verify an analytic
projection formula, a specified outlier example, rejection of a rank-deficient
model, GLS incompatibility without reference errors, CSV/JSON exchange,
deterministic synthetic replay, and the controller's truth-free input.

Run `padre benchmark --config configs/quickstart.json --output runs/quickstart`
for the full small suite. Check `manifest.json` hashes, `summary.csv` coverage,
and `decisions.csv` reasons. `ground_truth.csv` belongs only to evaluation;
its presence in output does not authorize passing it to the policy. The
reference summary was generated with the committed configuration and is an
illustration, not a cross-version bitwise numerical guarantee.
