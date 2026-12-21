"""Simple versioned JSON/CSV adapters; no assumed access to hidden truth."""
from __future__ import annotations

import csv
import json
from collections import OrderedDict
from pathlib import Path
from typing import Iterator

import numpy as np

from .contracts import CalibrationEvidence, MeasurementBatch, SCHEMA_VERSION, SystemSpec


def load_system(path: str | Path) -> SystemSpec:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if raw.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"expected system schema {SCHEMA_VERSION}")
    return SystemSpec(raw["system_id"], tuple(raw["channels"]), tuple(raw["units"]),
                      tuple(raw["state_names"]), np.asarray(raw["matrix"], float),
                      np.asarray(raw["sigma"], float))


def write_system(system: SystemSpec, path: str | Path) -> None:
    raw = dict(schema_version=SCHEMA_VERSION, system_id=system.system_id,
               channels=system.channels, units=system.units,
               state_names=system.state_names, matrix=system.matrix.tolist(),
               sigma=system.sigma.tolist())
    Path(path).write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")


def _read_rows(path: str | Path, required: tuple[str, ...]) -> list[dict[str, str]]:
    with Path(path).open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None or len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError("CSV needs a unique header")
        if not set(required).issubset(reader.fieldnames):
            raise ValueError("CSV is missing required channel or window columns")
        rows = list(reader)
    if not rows:
        raise ValueError("CSV has no measurements")
    return rows


class CSVMeasurementSource:
    def __init__(self, path: str | Path, system: SystemSpec):
        self.path = Path(path)
        self.system = system

    def iter_windows(self) -> Iterator[MeasurementBatch]:
        rows = _read_rows(self.path, ("window_id", *self.system.channels))
        windows: dict[str, list[list[float]]] = OrderedDict()
        for row in rows:
            key = row["window_id"]
            if not key:
                raise ValueError("window_id cannot be blank")
            windows.setdefault(key, []).append([float(row[channel])
                                                 for channel in self.system.channels])
        for key, values in windows.items():
            yield MeasurementBatch(key, self.system.channels, np.asarray(values))


def load_calibration_errors(path: str | Path, system: SystemSpec,
                            *, provenance: str) -> CalibrationEvidence:
    """Rows MUST be measured minus traceable reference, never raw readings."""
    rows = _read_rows(path, system.channels)
    values = np.asarray([[float(row[channel]) for channel in system.channels]
                         for row in rows], dtype=float)
    return CalibrationEvidence(values, provenance)
