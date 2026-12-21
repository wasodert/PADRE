"""Mathematical system fixtures; production models are loaded through connectors."""
from __future__ import annotations

import numpy as np
from .contracts import SystemSpec


def flow12() -> SystemSpec:
    """Synthetic twelve-channel, five-state flow network from ReconcileLab."""
    matrix = np.array([
        [1, 1, 1, 1, 1], [1, 1, 1, 0, 0], [0, 0, 0, 1, 1],
        [1, 1, 0, 0, 0], [0, 0, 1, 0, 0], [0, 0, 0, 1, 0],
        [0, 0, 0, 0, 1], *np.eye(5),
    ], dtype=float)
    return SystemSpec(
        "FLOW12", ("q0", "qA", "qB", "qA12", "qA3", "qB4", "qB5",
                   "l1", "l2", "l3", "l4", "l5"),
        ("m3/h",) * 12, ("l1", "l2", "l3", "l4", "l5"), matrix,
        np.array([1.1, .8, .8, .6, .5, .5, .5, .4, .4, .4, .4, .4]),
    )
