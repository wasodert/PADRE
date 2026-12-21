"""One public command line entry point for experiments and CSV reconciliation."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from .benchmark import run_benchmark
from .connectors import CSVMeasurementSource, load_calibration_errors, load_system
from .controller import ConservativePolicy, FixedPolicy
from .engine import METHODS, evaluate_candidates, fit_error_model


def reconcile_csv(system_path: Path, data_path: Path, output: Path,
                  calibration_path: Path | None, policy_name: str,
                  reference: str | None) -> Path:
    if output.exists():
        raise FileExistsError(f"refusing to overwrite output directory: {output}")
    system = load_system(system_path)
    if calibration_path and not reference:
        raise ValueError("--reference must describe the calibration reference")
    calibration = (load_calibration_errors(calibration_path, system, provenance=reference)
                   if calibration_path else None)
    models = {method: fit_error_model(system, method, calibration) for method in METHODS}
    policy = FixedPolicy("wls") if policy_name == "fixed" else ConservativePolicy()
    windows = list(CSVMeasurementSource(data_path, system).iter_windows())
    estimates: list[dict[str, str]] = []
    decisions: list[dict[str, str]] = []
    diagnostics: list[dict[str, str]] = []
    for batch in windows:
        candidates = evaluate_candidates(system, batch, models)
        for method, candidate in candidates.items():
            diagnostics.append(dict(window_id=batch.window_id, method=method,
                                    status=candidate.status, reason=candidate.reason,
                                    constraint_error=str(candidate.normalized_constraint_error)
                                    if candidate.normalized_constraint_error is not None else ""))
        chosen = policy.choose(system, batch, calibration, candidates)
        result = candidates.get(chosen.method) if chosen.method else None
        decisions.append(dict(window_id=batch.window_id, method=chosen.method or "ABSTAIN",
                              reason=chosen.reason,
                              status=result.status if result else "ABSTAIN"))
        if result is not None and result.status == "OK":
            estimates.append(dict(window_id=batch.window_id,
                                  **dict(zip(system.channels, map(str, result.estimate)))))
    output.mkdir(parents=True)
    for filename, fields, records in (
        ("reconciled.csv", ["window_id", *system.channels], estimates),
        ("decisions.csv", ["window_id", "method", "reason", "status"], decisions),
        ("candidates.csv", ["window_id", "method", "status", "reason", "constraint_error"], diagnostics),
    ):
        with (output / filename).open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(records)
    (output / "run.json").write_text(json.dumps({
        "schema_version": "padre.run.v1", "system_id": system.system_id,
        "policy": policy_name, "calibration_provenance": reference,
        "windows": len(windows), "estimates": len(estimates),
    }, indent=2) + "\n", encoding="utf-8")
    return output


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="padre")
    sub = parser.add_subparsers(dest="command", required=True)
    benchmark = sub.add_parser("benchmark", help="run a synthetic benchmark")
    benchmark.add_argument("--config", type=Path, required=True)
    benchmark.add_argument("--output", type=Path, required=True)
    reconcile = sub.add_parser("reconcile", help="reconcile CSV measurements")
    reconcile.add_argument("--system", type=Path, required=True)
    reconcile.add_argument("--data", type=Path, required=True)
    reconcile.add_argument("--output", type=Path, required=True)
    reconcile.add_argument("--calibration", type=Path)
    reconcile.add_argument("--reference", help="source of reference error vectors")
    reconcile.add_argument("--policy", choices=["fixed", "conservative"], default="fixed")
    args = parser.parse_args(argv)
    if args.command == "benchmark":
        print(run_benchmark(args.config, args.output))
    else:
        print(reconcile_csv(args.system, args.data, args.output,
                            args.calibration, args.policy, args.reference))


if __name__ == "__main__":
    main()
