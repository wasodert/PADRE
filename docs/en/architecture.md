# Architecture and module boundaries

[Русская версия](../ru/architecture.md) · [Interchange contracts](contracts.md)

PADRE v0.1 is a research prototype for observable, redundant **linear** models.
The engine only imports `contracts`; the controller only imports `contracts`;
connectors, simulation and benchmark assemble these independent components.
The CLI calls the same functions as programmatic users. Future nonlinear model
plugins must preserve explicit observability and unit semantics.

| Component | Input | Output | Boundary |
|---|---|---|---|
| `systems` / `contracts` | channel, unit, matrix and sigma specification | validated `SystemSpec` / `MeasurementBatch` | no estimator or truth |
| `engine` | system, current batch, optional reference error evidence | per-method `CandidateResult` | no scenario labels, controller or benchmark imports |
| `controller` | current batch, available candidates, optional reference evidence | `Decision` and reason | no ground truth or future observations |
| `connectors` | JSON system, CSV readings, optional **reference error** CSV | ordered measurement windows | no inferred calibration from unlabelled readings |
| `simulation` | scenario, system, seed | observations and separately held truth | synthetic data only |
| `benchmark` | versioned suite and modules | decisions, method errors, coverage, artifacts | alone receives truth, only after decisions |
| `cli` | arguments | saved outputs | no alternative implementation of estimation |

### Selection and failure contract

The candidate status vocabulary is `OK`, `INCOMPATIBLE`, `UNOBSERVABLE`,
`SOLVER_FAILED`; a policy may return `ABSTAIN`. Version 0.1 rejects an
unidentifiable system up front, so `UNOBSERVABLE` is reserved for later channel
masking and missing-data strategies. No estimator silently substitutes a
different objective when it fails. Reasons are human-readable for now; a later
contract revision will add stable machine-readable reason codes.

The conservative rule chooses Huber for a large WLS standardized residual,
otherwise GLS for strong reference-error correlation, otherwise WLS. It is an
**experimental baseline**. Its thresholds are not derived from a proven optimal
risk rule. Running several candidates and comparing their *estimates* is
permitted; directly comparing unrelated likelihood/objective values as though
they were the same loss is not.

### Interoperability

The first connector uses local CSV/JSON; additional connectors implement the
`MeasurementSource` protocol and convert into the same validated contracts.
External process models (for example IDAES/Pyomo models) are prospective
adapters, not dependencies of the linear core. The first release intentionally
does not provide an industrial communication or GUI adapter.

Theoretical statements live in `theory/` and link to method identifiers and
their assumptions. A theoretical claim is not inferred solely from benchmark
performance. Papers and the dissertation cite frozen experiment configurations
and artifact hashes, so revisions remain inspectable.
