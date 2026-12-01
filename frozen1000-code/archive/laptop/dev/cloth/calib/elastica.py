"""Copied from robosimstudio_materials/cloth.py (elastica cantilever droop)."""
from __future__ import annotations
import numpy as np

def elastica_droop(beta, *, steps: int = 400, shots: int = 80):
    """Tip droop of a heavy cantilever, as a fraction of its length.

    The strip is inextensible, clamped horizontally at ``s = 0`` and free at ``s = L``. With
    ``sigma = s/L``, ``theta`` the angle below horizontal and ``m = M L / B`` the scaled moment, it
    obeys ``dtheta/dsigma = m`` and ``dm/dsigma = beta (1 - sigma) cos(theta)``, with
    ``theta(0) = 0`` at the clamp and ``m(1) = 0`` at the free end. One group,
    ``beta = rho_A g L^3 / B``, sets the shape. Exact at any deflection, where the small-deflection
    formula is already 25% off once the tip has fallen a fifth of the overhang. Solved by shooting
    on ``m(0)``: the free-end moment is monotone in it, so bisection converges.

    Args:
        beta: ``rho_A g L^3 / B``, scalar or array. Zero is a rigid strip.
        steps: RK4 steps along the strip. The error goes as ``steps^-4``: 400 is past double precision.
        shots: Bisection iterations on the clamp moment.

    Returns:
        Tip droop over length in ``[0, 1)``, matching the shape of ``beta``.
    """
    b = np.atleast_1d(np.asarray(beta, dtype=np.float64))
    sigma = np.linspace(0.0, 1.0, steps + 1)[:-1]
    d = 1.0 / steps

    def integrate(m0: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """March every strip from clamp to tip; return ``(m(1), droop)``."""
        theta = np.zeros_like(b)
        m = m0.copy()
        z = np.zeros_like(b)
        for s in sigma:
            # k = (dtheta, dm, dz) at four stages. Only the load term depends on sigma explicitly.
            k1 = (m, b * (1.0 - s) * np.cos(theta), np.sin(theta))
            t2, m2 = theta + 0.5 * d * k1[0], m + 0.5 * d * k1[1]
            k2 = (m2, b * (1.0 - s - 0.5 * d) * np.cos(t2), np.sin(t2))
            t3, m3 = theta + 0.5 * d * k2[0], m + 0.5 * d * k2[1]
            k3 = (m3, b * (1.0 - s - 0.5 * d) * np.cos(t3), np.sin(t3))
            t4, m4 = theta + d * k3[0], m + d * k3[1]
            k4 = (m4, b * (1.0 - s - d) * np.cos(t4), np.sin(t4))
            theta = theta + (d / 6.0) * (k1[0] + 2.0 * k2[0] + 2.0 * k3[0] + k4[0])
            m = m + (d / 6.0) * (k1[1] + 2.0 * k2[1] + 2.0 * k3[1] + k4[1])
            z = z + (d / 6.0) * (k1[2] + 2.0 * k2[2] + 2.0 * k3[2] + k4[2])
        return m, -z

    # m(0) is negative and at most the rigid strip's beta/2 in magnitude, so [-beta, 0] brackets it.
    lo, hi = -b, np.zeros_like(b)
    for _ in range(shots):
        mid = 0.5 * (lo + hi)
        under = integrate(mid)[0] < 0.0
        lo = np.where(under, mid, lo)
        hi = np.where(under, hi, mid)
    droop = integrate(0.5 * (lo + hi))[1]
    droop = np.where(b <= 0.0, 0.0, droop)
    return droop if np.ndim(beta) else float(droop[0])


_CURVE: tuple[np.ndarray, np.ndarray] | None = None


BETA_MAX = 100.0
"""The largest ``beta`` the shooting is trusted at, where the table stops. Past it the strip curls
beyond vertical, the free-end moment is no longer monotone in the clamp moment and bisection fails:
droop falls back to 0.28 at ``beta = 300``, and finer integration does not help. At 100 the strip
already droops to 94% of its length."""

DROOP_BAND = (0.02, 0.80)
"""Droop ratios the inversion is well conditioned over. Below the band the reading is mostly
discretisation. Above it, fabrics a factor of two apart in rigidity look alike."""


def droop_curve() -> tuple[np.ndarray, np.ndarray]:
    """The tabulated ``(beta, droop)`` curve, solved once and reused.

    Raises:
        RuntimeError: If the curve is not monotone: the shooting broke down inside the table's range.
    """
    global _CURVE  # noqa: PLW0603
    if _CURVE is None:
        betas = np.logspace(-3.0, np.log10(BETA_MAX), 601)
        droops = elastica_droop(betas)
        if not np.all(np.diff(droops) > 0.0):
            bad = int(np.argmin(np.diff(droops)))
            raise RuntimeError(f"elastica curve is not monotone near beta={betas[bad]:.3g}; lower BETA_MAX")
        _CURVE = (betas, droops)
    return _CURVE


