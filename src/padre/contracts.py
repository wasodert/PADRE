"""Versioned in-memory contracts shared by independent PADRE components.

All arrays are channel ordered. Calibrated errors require traceable reference
values; raw operational readings are not themselves an error calibration set.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, Iterator

import numpy as np
from numpy.typing import NDArray


FloatArray = NDArray[np.float64]
SCHEMA_VERSION = "padre.v1"


@dataclass(frozen=True)
class SystemSpec:
    system_id: str
    channels: tuple[str, ...]
    units: tuple[str, ...]
    state_names: tuple[str, ...]
    matrix: FloatArray  # measured quantities = matrix @ latent state
    sigma: FloatArray   # declared standard deviations, same units as channels

    def __post_init__(self) -> None:
        matrix = np.array(self.matrix, dtype=float, copy=True)
        sigma = np.array(self.sigma, dtype=float, copy=True)
        m, d = matrix.shape if matrix.ndim == 2 else (0, 0)
        if not self.system_id or m == 0 or d == 0 or m <= d:
            raise ValueError("a redundant, nonempty linear system is required")
        if len(self.channels) != m or len(self.units) != m or len(self.state_names) != d:
            raise ValueError("channel, unit, state, and matrix dimensions differ")
        if len(set(self.channels)) != m or len(set(self.state_names)) != d:
            raise ValueError("channel and state names must be unique")
        if sigma.shape != (m,) or not np.isfinite(sigma).all() or np.any(sigma <= 0):
            raise ValueError("sigma must be finite and strictly positive per channel")
        if not np.isfinite(matrix).all() or np.linalg.matrix_rank(matrix) != d:
            raise ValueError("system must be finite and identifiable (full column rank)")
        matrix.setflags(write=False)
        sigma.setflags(write=False)
        object.__setattr__(self, "matrix", matrix)
        object.__setattr__(self, "sigma", sigma)


@dataclass(frozen=True)
class MeasurementBatch:
    window_id: str
    channels: tuple[str, ...]
    values: FloatArray  # repeated measurements: T by m

    def __post_init__(self) -> None:
        values = np.array(self.values, dtype=float, copy=True)
        if not self.window_id or values.ndim != 2 or values.shape[0] == 0:
            raise ValueError("nonempty two-dimensional measurement window required")
        if values.shape[1] != len(self.channels) or not np.isfinite(values).all():
            raise ValueError("measurements must be finite and channel aligned")
        values.setflags(write=False)
        object.__setattr__(self, "values", values)


@dataclass(frozen=True)
class CalibrationEvidence:
    errors: FloatArray  # measured minus reference value, one row per reference event
    provenance: str

    def __post_init__(self) -> None:
        errors = np.array(self.errors, dtype=float, copy=True)
        if errors.ndim != 2 or errors.shape[0] < 2 or not np.isfinite(errors).all():
            raise ValueError("calibration needs at least two finite reference error vectors")
        if not self.provenance.strip():
            raise ValueError("calibration reference provenance is required")
        errors.setflags(write=False)
        object.__setattr__(self, "errors", errors)


@dataclass(frozen=True)
class CandidateResult:
    method: str
    status: str  # OK, INCOMPATIBLE, UNOBSERVABLE, SOLVER_FAILED
    estimate: FloatArray | None = None
    residual: FloatArray | None = None
    normalized_constraint_error: float | None = None
    reason: str = ""


@dataclass(frozen=True)
class Decision:
    window_id: str
    method: str | None  # None means ABSTAIN
    reason: str
    alerts: tuple[str, ...] = ()


class MeasurementSource(Protocol):
    def iter_windows(self) -> Iterator[MeasurementBatch]: ...


class SelectionPolicy(Protocol):
    def choose(self, system: SystemSpec, batch: MeasurementBatch,
               calibration: CalibrationEvidence | None,
               candidates: dict[str, CandidateResult]) -> Decision: ...
