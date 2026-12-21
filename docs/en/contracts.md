# Input and output contracts, version 1

[Русская версия](../ru/contracts.md)

**System JSON** (`padre.v1`): `system_id`; ordered `channels`, `units`,
`state_names`; `matrix` of shape `(m,d)`; positive `sigma` of length `m`.
`m>d` and the matrix must have column rank `d`. The forward model is
`x = B @ theta`. These are **measured channel values**, not arbitrary
independent state variables. `sigma` uses the corresponding channel's unit.
See [`examples/flow12/system.json`](../../examples/flow12/system.json).

**Readings CSV**: header `window_id,<channel-1>,...,<channel-m>`; each row is
one repeat at an observation window. Multiple rows with the same window ID
form a batch. All readings must be finite. The current adapter has no time
alignment, quality flags, unit conversion or missing-value imputation.

**Optional calibration CSV**: the same ordered channel columns (no window ID
required), with one *measured-minus-reference* error vector per row. The
`--reference` CLI argument documents where the reference values came from.
`n >= m+1` is required for the current GLS covariance fit. If there is no
defensible reference, omit this file: WLS and Huber use the declared `sigma`,
while GLS reports `INCOMPATIBLE`. Raw historical readings do not satisfy this
contract merely by being plentiful.

**Benchmark config** (`padre.benchmark.v1`): integer `root_seed` and distinct
scenario objects. A scenario specifies `name`, `n_calibration`, `windows`,
`repeats`, `sessions`; correlated scenarios use `correlation`; impulse scenarios
use `outlier_probability` and `outlier_amplitude`. All scenario labels and
truth stay in simulation/evaluation code. A benchmark run writes a resolved
config, per-window candidate estimates, metrics and decisions, separate truth CSV, aggregate summary
and content hashes in `manifest.json`. `normalized_rmse = sqrt(mean(((x_hat-x_true)/sigma)^2))`
over channel values and successful windows; always inspect `coverage`.

In-memory Python dataclasses are the authoritative internal contracts.
External schemas have explicit versions; changing the meaning of a field
requires a new version and a migration example.
