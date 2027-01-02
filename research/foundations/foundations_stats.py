"""Least squares with Newey-West errors."""
from math import erfc, sqrt

import numpy as np


def ols(y: np.ndarray, x: np.ndarray, lags: int = 20):
    """Returns coefficients (intercept first), t values, R squared."""
    x = np.column_stack([np.ones(len(y)), x])
    inv = np.linalg.inv(x.T @ x)
    b = inv @ x.T @ y
    e = y - x @ b
    g = x * e[:, None]
    s = g.T @ g
    for k in range(1, lags + 1):
        m = g[k:].T @ g[:-k]
        s += (1 - k / (lags + 1)) * (m + m.T)
    return b, b / np.sqrt(np.diag(inv @ s @ inv)), 1 - e.var() / y.var()


def norm_sf(z: float) -> float:
    return erfc(z / sqrt(2)) / 2
