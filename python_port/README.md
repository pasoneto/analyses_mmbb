# Python port of the MATLAB feature extraction

Replaces `feature_extraction/{movement,tap}/utils/*.m` (1081 lines of MATLAB) so the
pipeline runs without a MATLAB licence.

## Equivalence

Verified against MATLAB's own stored output, kept in
`/Users/pdealcan/Documents/data/processed/golden_master_matlab/`:

| Battery | Feature | n values | exact (rel < 1e-9) | notes |
|---|---|---|---|---|
| movement | `ed` | 4844 | **100%** | |
| movement | `strength` | 4847 | **100%** | |
| movement | `periodVal` | 4846 | **100%** | |
| movement | `rms` | 4847 | **100%** | |
| movement | `proportion` | 12873 | **100%** | |
| movement | `phaseConsistency` | 12786 | 99.98% | 3 values, see below |
| tap | `itic` | 4070 | **100%** | |
| tap | `ordc` | 3417 | **100%** | against post-fix MATLAB |
| tap | `angc` | 3417 | **100%** | against post-fix MATLAB |
| tap | `bpmc`, `confidencec`, `metric_levelc` | 3414 | **100%** | |
| tap | `varc` | 4070 | 99.9% | 5 values differ by 1.9e-16 — float noise |
| tap | `driftc` | 4073 | 99.8% | 7 values, see below |

**Known differences, both on degenerate inputs where the result is meaningless in
either language:**

- `phaseConsistency`: 3 values from one segment whose bandpass output is numerically
  zero (max |y| = 7e-20). The Hilbert phase of that dust is arbitrary. Filter
  coefficients match MATLAB to 1e-12.
- `driftc`: 7 segments containing 0–4 taps, where fitting a line to ≤1 inter-tap
  interval is rank-deficient. MATLAB's QR and numpy's lstsq pick different solutions
  from an infinite family (MATLAB lands on exactly 2x numpy every time). These are
  the trials `valid_iti` already excludes.

Reproduce with `python3 verify_movement.py` and `python3 verify_tap.py`.

## MATLAB bugs found while porting

Reproduced bug-for-bug so equivalence is provable. Fixes belong in separate commits.

1. **`TapClass.kuramotoInternal` had `ibi = 60/bpm`** (seconds) while taps are in ms,
   making the Kuramoto phase 1000x too large. The order parameter sat exactly on its
   random-phase noise floor, 0.886/sqrt(N). **Fixed in the MATLAB and re-run.**
   `phase_sync` trial-to-trial reliability went 0.12 -> 0.56. `tap.py` keeps
   `IBI_SECONDS_BUG` to reproduce the old behaviour for verification.

2. **`drift` and `kuramoto` skip the first-beat removal.** `TapClass.m` declares
   `iti`/`variability`/`findMetricLevel` as `(obj, removeFirstN, n)` but `drift` and
   `kuramoto` as `(obj, n, removeFirstN)`. `run.m` calls all five as `(true, 3)`, so
   in the latter two the arguments arrive swapped: `execute = 3`, and `3 == true` is
   false in MATLAB, so `removeFirstBeats` returns the taps untouched. **Not fixed** —
   it changes every drift value. Reproduced in `tap.py`.

3. **`periodicityStrength.m` samples the autocorrelation one lag before each peak.**
   `find(diff(sign(diff(xc))) < 0)` returns `k`, but the peak of `xc` is at `k+1`;
   the code evaluates `xc(k)`. **Not fixed** — it changes every periodicity value.
   Reproduced in `matlab_compat.peak_indices_matlab`.

## MATLAB/numpy traps that silently change results

Each of these was found by diffing against MATLAB, not from documentation. They live
in `matlab_compat.py`.

- **`quantile`** — MATLAB uses the Hazen plateau `(i-0.5)/n`; numpy's default is
  `(i-1)/(n-1)`. `variability` is built on percentiles, so this matters.
- **`interp1` sorts X internally; `np.interp` does not** and returns garbage on
  unsorted input. Movement timestamps are non-monotonic whenever a recording restarts
  mid-trial — 38 of 556 silence trials.
- **`filtfilt` padding** — MATLAB uses `padlen = 3*(max(len(a),len(b))-1)`; scipy
  defaults to `3*max(len(a),len(b))`.
- **`run.m:44` drops rows with NaN in x/y/z but keeps rows with NaN `t`.**
- 1-based indexing in every peak/lag conversion.
- PCA component sign is arbitrary in both — harmless here, since every downstream use
  (autocorrelation, |FFT|^2, phase consistency) is sign-invariant.

## Files

| File | Contents |
|---|---|
| `matlab_compat.py` | MATLAB-semantics primitives |
| `movement.py` | port of `MovementClass.m` + `movement/utils/*.m` |
| `tap.py` | port of `TapClass.m` |
| `verify_movement.py`, `verify_tap.py` | equivalence checks against the golden master |

## Wiring

`movement/features.py` and `tap/features.py` now call `run_movement.py` and
`run_tap.py` instead of `matlab -batch run`. Nothing else in the pipeline changed:
`slice.py`, `merge_features.py`, `trial_qc.py`, `calculate_scores.py` and
`trial_scores.py` are untouched, and the intermediate files keep their exact column
layout. `run_all.py` needs no edit.

Verified end to end: `FEATURE_BATTERIES=tap,movement python3 feature_extraction_stage.py`
completes in ~2 min with no MATLAB, and produces the same row and participant counts
as the MATLAB pipeline (tap.csv 4017 rows / 618 participants, movement.csv 2176 / 453).

`run_movement.py` clears the temp directory before writing. `run.m` cleared nothing,
which is how stale temp tables corrupted this pipeline before
(`data_processing_and_quality.md` §9).

## Retiring the MATLAB

The `.m` files are no longer executed but are kept as the reference the port was
verified against, along with `golden_master_matlab/`. Do not delete either while the
port is still being trusted — `test_equivalence.py` needs the golden master to run.

## Regression test

    python3 test_equivalence.py

Re-runs both verifications and fails if any feature drops below its documented
agreement floor. Run it after touching `movement.py`, `tap.py` or `matlab_compat.py`.
