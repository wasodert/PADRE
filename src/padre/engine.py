"""Linear constrained reconciliation; no simulator or policy imports."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.linalg import null_space
from scipy.optimize import minimize

from .contracts import CalibrationEvidence, CandidateResult, MeasurementBatch, SystemSpec


METHODS = ("wls", "gls", "huber")


@dataclass(frozen=True)
class FittedErrorModel:
    method: str
    center: np.ndarray
    scale: np.ndarray
    covariance: np.ndarray | None = None
    incompatibility: str = ""


def fit_error_model(system: SystemSpec, method: str,
                    calibration: CalibrationEvidence | None) -> FittedErrorModel:
    if method not in METHODS:
        raise ValueError(f"unknown method: {method}")
    m = len(system.channels)
    if calibration is not None and calibration.errors.shape[1] != m:
        raise ValueError("calibration channel dimension does not match system")
    if calibration is None:
        center = np.zeros(m)
        scale = system.sigma.copy()
    else:
        errors = calibration.errors
        if method == "huber":
            center = np.median(errors, axis=0)
            mad = np.median(np.abs(errors - center), axis=0) / .67448975
            scale = np.maximum(mad, .25 * system.sigma)
        else:
            center = errors.mean(axis=0)
            scale = np.maximum(errors.std(axis=0, ddof=1), .25 * system.sigma)
    if method != "gls":
        return FittedErrorModel(method, center, scale)
    if calibration is None or len(calibration.errors) < m + 1:
        return FittedErrorModel(method, center, scale, incompatibility=(
            "GLS requires at least m+1 reference error vectors"))
    covariance = np.cov(calibration.errors, rowvar=False)
    covariance = .9 * covariance + .1 * np.diag(np.diag(covariance))
    eigenvalues, eigenvectors = np.linalg.eigh(covariance)
    eigenvalues = np.maximum(eigenvalues, (.1 * system.sigma.min()) ** 2)
    covariance = (eigenvectors * eigenvalues) @ eigenvectors.T
    return FittedErrorModel(method, center, scale, covariance)


def _estimate(system: SystemSpec, batch: MeasurementBatch,
              model: FittedErrorModel) -> np.ndarray:
    B = system.matrix
    adjusted = batch.values - model.center
    y = adjusted.mean(axis=0)
    if model.method == "gls":
        precision_B = np.linalg.solve(model.covariance, B)
        state = np.linalg.solve(B.T @ precision_B,
                                precision_B.T @ y)
    else:
        weighted_B = B / model.scale[:, None]
        weighted_y = y / model.scale
        state = np.linalg.lstsq(weighted_B, weighted_y, rcond=None)[0]
    if model.method == "huber":
        def loss_and_jac(theta: np.ndarray) -> tuple[float, np.ndarray]:
            standardized = (adjusted - B @ theta) / model.scale
            magnitude = np.abs(standardized)
            loss = np.where(magnitude <= 1.5, .5 * standardized**2,
                            1.5 * magnitude - 1.125)
            score = np.clip(standardized, -1.5, 1.5) / model.scale
            gradient = -(score.sum(axis=0) @ B) / standardized.size
            return float(loss.mean()), gradient

        solved = minimize(loss_and_jac, state, jac=True, method="BFGS",
                          options={"gtol": 1e-8, "maxiter": 200})
        value, gradient = loss_and_jac(solved.x)
        if not np.isfinite(value) or not np.isfinite(solved.x).all() or (
            not solved.success and np.max(np.abs(gradient)) > 1e-5
        ):
            raise RuntimeError(f"Huber optimizer failed: {solved.message}")
        state = solved.x
    return B @ state


def reconcile(system: SystemSpec, batch: MeasurementBatch,
              model: FittedErrorModel) -> CandidateResult:
    if batch.channels != system.channels:
        raise ValueError("measurement channels must match the system in order")
    if model.method not in METHODS:
        raise ValueError("unsupported fitted method")
    if model.incompatibility:
        return CandidateResult(model.method, "INCOMPATIBLE", reason=model.incompatibility)
    try:
        estimate = _estimate(system, batch, model)
        residual = batch.values.mean(axis=0) - estimate - model.center
        constraints = null_space(system.matrix.T).T
        violation = float(np.max(np.abs(constraints @ estimate) / system.sigma.mean()))
        return CandidateResult(model.method, "OK", estimate, residual, violation)
    except (np.linalg.LinAlgError, RuntimeError) as error:
        return CandidateResult(model.method, "SOLVER_FAILED", reason=str(error))


def evaluate_candidates(system: SystemSpec, batch: MeasurementBatch,
                        models: dict[str, FittedErrorModel]) -> dict[str, CandidateResult]:
    return {method: reconcile(system, batch, model) for method, model in models.items()}
