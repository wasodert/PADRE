"""Reproducible evaluator; this is the only module that reads simulated truth."""
from __future__ import annotations

import csv
import hashlib
import json
import platform
from collections import defaultdict
from pathlib import Path

import numpy as np
import scipy

from . import __version__
from .controller import ConservativePolicy
from .engine import METHODS, evaluate_candidates, fit_error_model
from .simulation import ScenarioSpec, generate_session
from .systems import flow12


def _write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _plot_summary(path: Path, rows: list[dict], scenarios: list[str]) -> None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return  # CSV remains the authoritative numeric output.
    labels = [*METHODS, "conservative"]
    positions = np.arange(len(scenarios))
    fig, axis = plt.subplots(figsize=(max(8, len(scenarios) * 2.8), 4.5))
    for j, method in enumerate(labels):
        values = [next((r["normalized_rmse"] for r in rows
                        if r["scenario"] == scenario and r["method"] == method), np.nan)
                  for scenario in scenarios]
        axis.bar(positions + (j - 1.5) * .19, values, width=.18, label=method)
    axis.set_xticks(positions, scenarios)
    axis.set_ylabel("Normalized RMSE (lower is better)")
    axis.legend()
    axis.grid(axis="y", alpha=.2)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def run_benchmark(config_path: str | Path, output: str | Path) -> Path:
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    if config.get("schema_version") != "padre.benchmark.v1":
        raise ValueError("unsupported benchmark schema")
    seed = config["root_seed"]
    if not isinstance(seed, int):
        raise ValueError("root_seed must be an integer")
    specs = [ScenarioSpec(**item) for item in config["scenarios"]]
    if not specs or len({s.name for s in specs}) != len(specs):
        raise ValueError("suite needs distinct scenario names")
    out = Path(output)
    if out.exists():
        raise FileExistsError(f"refusing to overwrite benchmark: {out}")
    out.mkdir(parents=True)
    (out / "config.resolved.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    system = flow12()
    case_rows: list[dict] = []
    decisions: list[dict] = []
    truth_rows: list[dict] = []
    candidate_rows: list[dict] = []
    controller = ConservativePolicy()
    for spec in specs:
        for session_index in range(spec.sessions):
            generated = generate_session(system, spec, seed, session_index)
            models = {method: fit_error_model(system, method, generated.calibration)
                      for method in METHODS}
            for time, batch in enumerate(generated.measurements):
                # The engine and controller receive only the batch and calibration.
                candidates = evaluate_candidates(system, batch, models)
                choice = controller.choose(system, batch, generated.calibration, candidates)
                for method, result in candidates.items():
                    candidate_rows.append(dict(
                        scenario=spec.name, session=session_index, time=time,
                        window_id=batch.window_id, method=method, status=result.status,
                        estimate_values=json.dumps(result.estimate.tolist()) if result.estimate is not None else "",
                        residual_values=json.dumps(result.residual.tolist()) if result.residual is not None else "",
                        constraint_error=result.normalized_constraint_error if result.normalized_constraint_error is not None else "",
                        reason=result.reason))
                decisions.append(dict(scenario=spec.name, session=session_index, time=time,
                                      window_id=batch.window_id, selected=choice.method or "ABSTAIN",
                                      reason=choice.reason))
                truth = generated.truth[time]
                truth_rows.append(dict(scenario=spec.name, session=session_index, time=time,
                                       window_id=batch.window_id, values=json.dumps(truth.tolist())))
                for method, result in [*candidates.items(), ("conservative", candidates[choice.method]
                                                     if choice.method else None)]:
                    status = result.status if result is not None else "ABSTAIN"
                    mse = (float(np.mean(((result.estimate - truth) / system.sigma)**2))
                           if result is not None and result.status == "OK" else "")
                    case_rows.append(dict(scenario=spec.name, session=session_index, time=time,
                                          method=method, status=status, mse=mse))
    _write_csv(out / "case_metrics.csv", ["scenario", "session", "time", "method", "status", "mse"], case_rows)
    _write_csv(out / "candidate_estimates.csv", ["scenario", "session", "time", "window_id",
                                               "method", "status", "estimate_values", "residual_values",
                                               "constraint_error", "reason"], candidate_rows)
    _write_csv(out / "decisions.csv", ["scenario", "session", "time", "window_id", "selected", "reason"], decisions)
    _write_csv(out / "ground_truth.csv", ["scenario", "session", "time", "window_id", "values"], truth_rows)
    groups: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for row in case_rows:
        groups[(row["scenario"], row["method"])].append(row)
    summary = []
    for (scenario, method), group in sorted(groups.items()):
        good = [float(row["mse"]) for row in group if row["status"] == "OK"]
        summary.append(dict(scenario=scenario, method=method, windows=len(group),
                            successful=len(good), coverage=len(good)/len(group),
                            normalized_rmse=float(np.sqrt(np.mean(good))) if good else ""))
    _write_csv(out / "summary.csv", ["scenario", "method", "windows", "successful",
                                     "coverage", "normalized_rmse"], summary)
    _plot_summary(out / "summary.png", summary, [s.name for s in specs])
    files = {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
             for path in sorted(out.iterdir()) if path.is_file()}
    source_hashes = {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                     for path in sorted(Path(__file__).parent.glob("*.py"))}
    manifest = dict(schema_version="padre.manifest.v1", version=__version__,
                    python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                    seed=seed, system_id=system.system_id, source_sha256=source_hashes,
                    file_sha256=files)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return out
