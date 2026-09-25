"""MATLAB-compatible primitives.

Each function here exists because the obvious numpy/scipy equivalent differs from
MATLAB in a way that silently changes results. Every difference below was found by
diffing against MATLAB output, not by reading documentation.
"""
import numpy as np
from scipy import signal


def quantile(x, q):
    """MATLAB `quantile`: linear interpolation on the Hazen plateau, (i-0.5)/n,
    clamped to min/max outside. numpy's default ('linear', (i-1)/(n-1)) differs."""
    x = np.sort(np.asarray(x, float))
    n = x.size
    if n == 0:
        return np.nan
    if n == 1:
        return float(x[0])
    p = (np.arange(1, n + 1) - 0.5) / n
    return np.interp(q, p, x)


def interp1_linear(xp, fp, x):
    """MATLAB `interp1(...,'linear')`. MATLAB sorts X internally; np.interp assumes
    X is already sorted and returns garbage otherwise. Movement timestamps are
    non-monotonic whenever a recording restarts mid-trial, so this matters."""
    o = np.argsort(xp, kind='stable')
    return np.interp(x, np.asarray(xp)[o], np.asarray(fp)[o])


def unique_stable(a):
    """MATLAB `unique(a,'stable')`: first occurrence, original order preserved."""
    _, idx = np.unique(a, return_index=True)
    return np.sort(idx)


def xcorr_nonneg(x):
    """Non-negative-lag half of MATLAB `xcorr(x)` for a vector, raw (unscaled)."""
    c = np.correlate(x, x, 'full')
    return c[c.size // 2:]


def peak_indices_matlab(xc):
    """Indices used by periodicityStrength.m.

    MATLAB: peaklags = find(diff(sign(diff(xc))) < 0), then it evaluates xc(peaklags).
    `find` returns k, but the actual peak of xc is at k+1, so the MATLAB code samples
    the autocorrelation one lag BEFORE each peak. Reproduced verbatim: correcting it
    changes every periodicity value.
    """
    return np.where(np.diff(np.sign(np.diff(xc))) < 0)[0]


def first_pca(accel):
    """computeFirstPCA.m -> [time, score(:,1)]. Component sign is arbitrary in both
    MATLAB and numpy; every downstream use (autocorrelation, |FFT|^2, phase
    consistency) is sign-invariant."""
    X = accel[:, 1:]
    U, S, _ = np.linalg.svd(X - X.mean(0), full_matrices=False)
    return np.column_stack([accel[:, 0], (U * S)[:, 0]])


def filtfilt(b, a, x):
    """MATLAB `filtfilt`: odd reflection with padlen = 3*(max(len(a),len(b))-1).
    scipy defaults to 3*max(len(a),len(b)), which shifts the filtered edges."""
    n = max(len(a), len(b))
    return signal.filtfilt(b, a, x, padtype='odd', padlen=3 * (n - 1))
