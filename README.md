# PADRE

**Process-Adaptive Data Reconciliation Engine** is an open research prototype for
constrained measurement estimation and reproducible comparisons of reconciliation
methods. [Русская версия](README.ru.md).

The first release implements **redundant linear systems** with WLS, covariance-aware
GLS, and Huber estimators. It has a CSV/JSON input path, three synthetic FLOW12
scenarios, a fixed policy, and an *experimental* conservative selector. It does
not yet support nonlinear models, missing measurements, a GUI, validated fault
localization, or a deployable general-purpose adaptive policy.

## Quickstart

Python 3.11 or newer is required. From the repository root:

```bash
python -m venv .venv
. .venv/bin/activate  # Windows PowerShell: .venv\\Scripts\\Activate.ps1
python -m pip install -e '.[benchmark]'
padre benchmark --config configs/quickstart.json --output runs/quickstart
padre reconcile --system examples/flow12/system.json \
  --data examples/flow12/readings.csv --output runs/csv-demo --policy fixed
python -m unittest discover -s tests -v
```

Use a **new output path** for each run. Benchmark outputs include
`summary.csv`, `case_metrics.csv`, `candidate_estimates.csv`, `decisions.csv`, `ground_truth.csv`,
`config.resolved.json`, `manifest.json`, and (if matplotlib is installed)
`summary.png`. Lower normalized RMSE is better. Coverage is reported separately;
a method that fails on windows is not comparable through conditional RMSE alone.
The small illustrative reference table is in
[`benchmarks/reference/quickstart_summary.csv`](benchmarks/reference/quickstart_summary.csv).

The CSV command does not need access to ground truth. Without calibration it uses
the declared channel standard deviations and a zero error center; GLS is then
unavailable. The optional `--calibration errors.csv --reference 'reference source'`
must contain **measured minus known reference** error vectors, not raw readings.
Do not treat simulated reference errors as if a live plant supplied them.

## Research status

The normal, correlated and impulse scenarios have different fixed-method leaders
in the supplied *synthetic* quickstart. The conservative selector loses a little
accuracy against the best fixed method in the impulse scenario. These observations
motivate improved identification and independent tests; they are not proof of
adaptive superiority or industrial applicability. The only mathematical derivation
included now is the linear WLS/GLS baseline under known-model assumptions.

- [Architecture and module contracts](docs/en/architecture.md)
- [Related tools and integration questions](docs/en/ecosystem.md)
- [CSV/JSON interchange specification](docs/en/contracts.md)
- [Living research plan and alternatives](docs/en/research-plan.md)
- [Baseline theorem and limitations](theory/en/linear-baseline.md)
- [Reproducibility and test guide](tests/README.md)
- [Paper and dissertation workspaces](papers/README.md)

Generated outputs belong under `runs/` and are excluded from Git. The repository
contains source, small examples and a reference summary; regenerate plots and
full outputs from the committed configuration. See [CHANGELOG](CHANGELOG.md) for
major changes and [CONTRIBUTING](CONTRIBUTING.md) for contribution rules.
