"""Python port of MovementClass.m and its utils/ helpers.

Bug-for-bug faithful to the MATLAB it replaces: verified against
stage2/movement_features.csv, the stored MATLAB output. Where the MATLAB does
something wrong (see peak_indices_matlab), the behaviour is reproduced and
flagged rather than corrected, so equivalence is provable. Fixes go in as
separate, reviewable changes.
"""
import numpy as np
import pandas as pd
from scipy import signal
from matlab_compat import (quantile, interp1_linear, unique_stable, xcorr_nonneg,
                           peak_indices_matlab, first_pca, filtfilt)

FS = 100  # Hz, upsampling target


def upsample(accel):
    """upsample.m — linear interpolation onto a uniform 100 Hz grid, no extrapolation."""
    t, x = accel[:, 0], accel[:, 1:]
    ia = unique_stable(t)
    tu, xu = t[ia], x[ia]
    tr = np.arange(t[0], t[-1] + 1e-9, 1000.0 / FS)
    return np.column_stack([tr] + [interp1_linear(tu, xu[:, j], tr) for j in range(xu.shape[1])])


def effective_dimensionality(accel):
    """effectiveDimensionality.m — prod(lambda_i ^ -lambda_i) over normalised eigenvalues."""
    C = np.cov(accel[:, 1:], rowvar=False, ddof=1)
    ev = np.linalg.eigvalsh(C)
    lam = ev / ev.sum()
    return float(np.prod(lam ** (-lam)))


def periodicity_strength(pca_accel):
    """periodicityStrength.m — largest non-zero-lag autocorrelation peak / zero-lag.

    An empty segment returns 0, not NaN: MATLAB's xcorr of an empty vector yields no
    peaks, which falls into the `isempty(peaklags)` branch. Verified against MATLAB.
    """
    if pca_accel.shape[0] == 0:
        return 0.0
    xc = xcorr_nonneg(pca_accel[:, 1])
    pk = peak_indices_matlab(xc)
    return 0.0 if pk.size == 0 or xc[0] == 0 else float(xc[pk].max() / xc[0])


def estimate_tempo(pca_accel):
    """estimateTempo.m — first autocorrelation peak beyond 200 ms, as BPM."""
    if pca_accel.size == 0:
        return np.nan
    time = pca_accel[:, 0] - pca_accel[:, 0].min()
    acf = xcorr_nonneg(pca_accel[:, 1])
    skip = int(np.ceil(200 * FS / 1000))          # 20 samples
    if acf.size <= skip:
        return np.nan
    idx = int(np.argmax(acf[skip:])) + skip       # 0-based index into acf and time
    lag_ms = time[idx]
    return 60000.0 / lag_ms if lag_ms != 0 else np.inf


def prop_sync_power(pca_accel, bpm):
    """propSyncPower.m — share of spectral power within +/-5% of each metric level."""
    x = pca_accel[:, 1]
    n = x.size
    power = np.abs(np.fft.fft(x)) ** 2
    freqs = np.arange(n) * (FS / n)
    half = int(np.ceil(n / 2))
    freqs, power = freqs[:half], power[:half]
    bpm_axis = freqs * 60
    total = power.sum()
    out = np.zeros(3)
    for i, level in enumerate([bpm / 2, bpm, bpm * 2]):
        sel = (bpm_axis >= level * 0.95) & (bpm_axis <= level * 1.05)
        out[i] = power[sel].sum() / total
    return out


def phase_consistency(pca_accel, beat_times, bpm):
    """vectorLength.m — bandpass around the tempo, Hilbert phase, consistency at beats."""
    if pca_accel.shape[0] < 1000:                 # < 10 s at 100 Hz
        return np.array([np.nan, np.nan, np.nan])
    f0 = bpm / 60.0
    lo, hi = f0 - 0.2 * f0, f0 + 0.2 * f0
    b, a = signal.butter(2, [lo / (FS / 2), hi / (FS / 2)], btype='bandpass')
    time, x = pca_accel[:, 0], pca_accel[:, 1]
    phase = np.angle(signal.hilbert(filtfilt(b, a, x)))
    bt = np.asarray(beat_times, float)
    if bt.ndim > 1:
        bt = bt[:, 0]
    half = bt[::2]
    orig_idx = np.arange(1, bt.size + 1)
    double = np.interp(np.arange(1, bt.size + 0.5, 0.5), orig_idx, bt)
    out = np.zeros(3)
    for i, levels in enumerate([half, bt, double]):
        idx = np.abs(time[None, :] - np.asarray(levels)[:, None]).argmin(axis=1)
        out[i] = np.abs(np.mean(np.exp(1j * phase[idx])))
    return out


def divide_by_tempo_changes(mat, tempo_changes):
    """divideAccelByTempoChanges.m — half-open windows, (prev, cur]."""
    t = mat[:, 0]
    tc = np.asarray(tempo_changes, float).ravel()
    out = [mat[t <= tc[0], :]]
    for i in range(len(tc) - 1):
        out.append(mat[(t > tc[i]) & (t <= tc[i + 1]), :])
    out.append(mat[t > tc[-1], :])
    return out


class MovementTrial:
    """MovementClass.m — upsample, then PCA on the upsampled signal, then segment."""

    def __init__(self, accel, tempo_changes=None, bpms=None, beat_times=None):
        self.segmented = tempo_changes is not None
        self.accel_upsampled = upsample(accel)
        self.pca1st = first_pca(self.accel_upsampled)
        self.bpms = None if bpms is None else np.asarray(bpms, float).ravel()
        if self.segmented:
            self.accel_upsampled = divide_by_tempo_changes(self.accel_upsampled, tempo_changes)
            self.pca1st = divide_by_tempo_changes(self.pca1st, tempo_changes)
            bt = np.asarray(beat_times, float).reshape(-1, 1)
            self.beat_times = divide_by_tempo_changes(bt, tempo_changes)

    def features(self):
        """Returns the six features MATLAB writes, as lists of 3 (one per segment)."""
        nan3 = [np.nan] * 3
        if not self.segmented:
            return dict(
                rms=[float(np.sqrt(np.mean((self.accel_upsampled[:, 1:] ** 2).sum(1))))] + [np.nan] * 2,
                strength=[periodicity_strength(self.pca1st)] + [np.nan] * 2,
                periodVal=[estimate_tempo(self.pca1st)] + [np.nan] * 2,
                ed=[effective_dimensionality(self.accel_upsampled)] + [np.nan] * 2,
                phaseConsistency=nan3, proportion=nan3)
        rms, st, pv, ed, pc, pr = [], [], [], [], [], []
        for i, (au, p) in enumerate(zip(self.accel_upsampled, self.pca1st)):
            rms.append(float(np.sqrt(np.mean((au[:, 1:] ** 2).sum(1)))) if len(au) else np.nan)
            st.append(periodicity_strength(p))
            pv.append(estimate_tempo(p) if len(p) else np.nan)
            ed.append(effective_dimensionality(au) if len(au) > 1 else np.nan)
            bpm = self.bpms[i]
            pr.append(prop_sync_power(p, bpm) if len(p) else np.array(nan3))
            pc.append(phase_consistency(p, self.beat_times[i], bpm) if len(p) else np.array(nan3))
        return dict(rms=rms, strength=st, periodVal=pv, ed=ed,
                    phaseConsistency=pc, proportion=pr)
