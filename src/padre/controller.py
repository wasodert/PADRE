"""Observable-only policies. No scenario identity or truth is accepted."""
from __future__ import annotations

import numpy as np

from .contracts import CalibrationEvidence, CandidateResult, Decision, MeasurementBatch, SystemSpec


class FixedPolicy:
    def __init__(self, method: str = "wls") -> None:
        self.method = method

    def choose(self, system: SystemSpec, batch: MeasurementBatch,
               calibration: CalibrationEvidence | None,
               candidates: dict[str, CandidateResult]) -> Decision:
        selected = candidates.get(self.method)
        if selected is None or selected.status != "OK":
            return Decision(batch.window_id, None, f"{self.method} unavailable; abstain")
        return Decision(batch.window_id, self.method, "fixed configured method")


class ConservativePolicy:
    """Exploratory rule, not a validated or universally optimal controller."""

    def choose(self, system: SystemSpec, batch: MeasurementBatch,
               calibration: CalibrationEvidence | None,
               candidates: dict[str, CandidateResult]) -> Decision:
        baseline = candidates.get("wls")
        if baseline is None or baseline.status != "OK":
            return Decision(batch.window_id, None, "WLS baseline unavailable; abstain")
        standardized = np.abs(baseline.residual / system.sigma)
        if standardized.max() >= 2.5 and candidates.get("huber", baseline).status == "OK":
            return Decision(batch.window_id, "huber", "large current normalized residual")
        if calibration is not None and len(calibration.errors) >= len(system.channels) + 1:
            corr = np.corrcoef(calibration.errors, rowvar=False)
            offdiag = np.abs(corr[np.triu_indices(len(system.channels), k=1)])
            if (np.nanmax(offdiag) >= .6 and
                    candidates.get("gls", baseline).status == "OK"):
                return Decision(batch.window_id, "gls", "calibration correlation exceeds 0.6")
        return Decision(batch.window_id, "wls", "conservative baseline")
