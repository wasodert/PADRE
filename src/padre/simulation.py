"""Synthetic flow scenarios. Truth is returned separately for benchmark evaluation."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json

import numpy as np

from .contracts import CalibrationEvidence, MeasurementBatch, SystemSpec


SCENARIOS = ("normal", "correlated", "sensor_impulses")


@dataclass(frozen=True)
class ScenarioSpec:
    name: str
    n_calibration: int
    windows: int
    repeats: int
    sessions: int
    correlation: float = .85
    outlier_probability: float = .15
    outlier_amplitude: float = 12.0

    def __post_init__(self) -> None:
        if self.name not in SCENARIOS or min(self.n_calibration, self.windows,
                                              self.repeats, self.sessions) < 1:
            raise ValueError("invalid scenario dimensions or family")
        if not 0 <= self.correlation < 1 or not 0 <= self.outlier_probability <= 1:
            raise ValueError("scenario probabilities must be in range")
        if self.outlier_amplitude < 0:
            raise ValueError("outlier amplitude must be nonnegative")


@dataclass(frozen=True)
class SyntheticSession:
    calibration: CalibrationEvidence
    measurements: tuple[MeasurementBatch, ...]
    truth: np.ndarray  # evaluator only: never passed to controller or engine


def _rng(seed: int, system_id: str, scenario: str, session: int, role: str):
    raw = json.dumps([seed, system_id, scenario, session, role]).encode()
    digest = hashlib.sha256(raw).digest()
    return np.random.default_rng(np.frombuffer(digest, dtype="<u4"))


def _errors(rng: np.random.Generator, system: SystemSpec,
            spec: ScenarioSpec, shape: tuple[int, int]) -> np.ndarray:
    z = rng.normal(size=shape)
    if spec.name == "correlated":
        common = rng.normal(size=(shape[0], 1))
        z[:, :4] = np.sqrt(1 - spec.correlation) * z[:, :4] + np.sqrt(spec.correlation) * common
    if spec.name == "sensor_impulses":
        mask = rng.random(shape[0]) < spec.outlier_probability
        z[:, 3] += mask * spec.outlier_amplitude * rng.normal(size=shape[0])
    return z * system.sigma


def generate_session(system: SystemSpec, spec: ScenarioSpec,
                     seed: int, session: int) -> SyntheticSession:
    m = len(system.channels)
    cal = _errors(_rng(seed, system.system_id, spec.name, session, "calibration"),
                  system, spec, (spec.n_calibration, m))
    states = _rng(seed, system.system_id, spec.name, session, "states").uniform(
        12, 25, size=(spec.windows, len(system.state_names)))
    truth = states @ system.matrix.T
    errors = _errors(_rng(seed, system.system_id, spec.name, session, "operation"),
                     system, spec, (spec.windows * spec.repeats, m))
    noisy = truth[:, None, :] + errors.reshape(spec.windows, spec.repeats, m)
    measurements = tuple(MeasurementBatch(f"s{session:03d}_w{t:03d}", system.channels, noisy[t])
                         for t in range(spec.windows))
    return SyntheticSession(CalibrationEvidence(cal, "synthetic reference errors"),
                            measurements, truth)
