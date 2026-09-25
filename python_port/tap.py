"""Python port of TapClass.m.

Verified against golden_master_matlab/tap_metrics_MATLAB_prefix.csv — MATLAB output
from before the ibi unit fix. `IBI_SECONDS_BUG` reproduces that bug so equivalence is
provable; set it False for the corrected behaviour (ibi in ms, matching the taps).
"""
import numpy as np
from matlab_compat import quantile

# The MATLAB this replaces computed ibi = 60/bpm (seconds) while taps are in ms,
# making the Kuramoto phase 1000x too large and the order parameter pure noise.
# Kept switchable so the port can be verified bug-for-bug against stored output.
IBI_SECONDS_BUG = False


def median_diff(taps):
    return float(np.median(np.diff(taps))) if len(taps) > 1 else np.nan


def remove_outliers(d):
    q1, q3 = quantile(d, .25), quantile(d, .75)
    iqr = q3 - q1
    return d[(d >= q1 - 1.5 * iqr) & (d <= q3 + 1.5 * iqr)]


def variability(taps):
    if len(taps) < 2:
        return np.nan
    d = remove_outliers(np.diff(taps))
    md = median_diff(taps)
    if md == 0 or len(d) == 0:
        return np.nan
    return float((quantile(d, .9) - quantile(d, .1)) / md)


def drift(taps):
    if len(taps) < 2:
        return np.nan
    d = np.diff(taps)
    return float(np.polyfit(np.arange(1, len(d) + 1), d, 1)[0])


def find_metric_level(taps, bpm_original):
    """Closest metric level to the performed tempo, with a separation confidence."""
    if len(taps) < 2:
        return np.nan, np.nan, np.nan
    # MATLAB returns Inf for 60000/0 (duplicate taps -> zero median ITI); plain
    # Python float division raises instead.
    with np.errstate(divide='ignore', invalid='ignore'):
        performed = np.divide(60000.0, np.float64(median_diff(taps)))
    values = np.array([bpm_original / 2, bpm_original, bpm_original * 2])
    labels = np.array(['half', 'original', 'double'])
    order = np.argsort(np.abs(values - performed), kind='stable')
    diffs = np.abs(values - performed)[order]
    return labels[order][0], float(values[order][0]), float(1 - diffs[0] / diffs[1])


def kuramoto(taps, bpm_original):
    """Order parameter and phase angle. Note the phase is measured against a grid
    anchored at trial onset, not at the beat times — deliberate, since the time the
    participant actually heard each beat is not recoverable."""
    if len(taps) < 2:
        return np.nan, np.nan
    _, bpm_performed, _ = find_metric_level(taps, bpm_original)
    with np.errstate(divide='ignore', invalid='ignore'):
        num = np.float64(60.0 if IBI_SECONDS_BUG else 60000.0)
        ibi = np.divide(num, np.float64(bpm_performed))
        rv = np.mean(np.exp(1j * 2 * np.pi * np.asarray(taps, float) / ibi))
    return float(np.abs(rv)), float(np.angle(rv))


def divide_by_tempo_changes(taps, tempo_changes):
    """divideTapByTempoChanges.m — sorts both, then half-open windows."""
    tc = np.sort(np.asarray(tempo_changes, float).ravel())
    t = np.sort(np.asarray(taps, float).ravel())
    out = [t[t <= tc[0]]]
    for i in range(len(tc) - 1):
        out.append(t[(t > tc[i]) & (t <= tc[i + 1])])
    out.append(t[t > tc[-1]])
    return out


def remove_first_beats(taps, beat_times, n=3, execute=True):
    """removeFirstBeats.m — drops taps before the nth BEAT (not the first n taps)."""
    if not execute:
        return np.asarray(taps, float)
    bt = np.sort(np.asarray(beat_times, float).ravel())
    t = np.sort(np.asarray(taps, float).ravel())
    return t[t > bt[n - 1]]


class TapTrial:
    def __init__(self, taps, tempo_changes=None, bpms=None, beat_times=None):
        self.segmented = tempo_changes is not None
        if self.segmented:
            self.taps = divide_by_tempo_changes(taps, tempo_changes)
            self.beat_times = divide_by_tempo_changes(beat_times, tempo_changes)
            self.bpms = np.asarray(bpms, float).ravel()
        else:
            self.taps = np.asarray(taps, float)

    def features(self, remove_first_n=True, n=3):
        """Silence trials get no first-beat removal and no Kuramoto — matching the
        MATLAB, which only reaches those code paths when tempo changes are present."""
        if not self.segmented:
            t = self.taps
            return [dict(itic=median_diff(t), varc=variability(t), driftc=drift(t),
                         ordc=np.nan, angc=np.nan, metric_levelc=np.nan,
                         bpmc=np.nan, confidencec=np.nan, bpm=np.nan, segment=1)]
        out = []
        for i, (seg, bt) in enumerate(zip(self.taps, self.beat_times)):
            # TapClass.m declares iti/variability/findMetricLevel as (obj, removeFirstN, n)
            # but drift/kuramoto as (obj, n, removeFirstN). run.m calls all five the same
            # way, so in drift/kuramoto the arguments arrive swapped: execute = 3, and
            # `3 == true` is false in MATLAB, so those two skip the first-beat removal
            # entirely. Reproduced verbatim -- "fixing" it changes every drift value.
            t = remove_first_beats(seg, bt, n, remove_first_n)   # trimmed
            u = np.sort(np.asarray(seg, float))                  # untrimmed
            ml, bpmc, conf = find_metric_level(t, self.bpms[i])
            o, ang = kuramoto(u, self.bpms[i])
            out.append(dict(itic=median_diff(t), varc=variability(t), driftc=drift(u),
                            ordc=o, angc=ang, metric_levelc=ml, bpmc=bpmc,
                            confidencec=conf, bpm=self.bpms[i], segment=i + 1))
        return out
