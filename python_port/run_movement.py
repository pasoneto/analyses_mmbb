"""Replaces movement/run.m — walks movement_sliced/ and writes the per-trial tables
that merge_features.py consumes.

Column layout matches the MATLAB exactly, including the quirk that a silence trial
writes a bare `rms` column (scalar) while a segmented trial writes `rms_1..3`.

Unlike run.m, the output directory is cleared first. run.m cleared nothing, which is
how stale temp tables corrupted this pipeline before (data_processing_and_quality.md
§9). Leaving that hazard in place while removing the MATLAB would be a regression.
"""
import os, sys, glob, shutil
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from movement import MovementTrial

SLICED = '/Users/pdealcan/Documents/data/processed/movement_sliced/'
TEMP   = '/Users/pdealcan/Documents/code/mmbb/analyses/movement/utils/temp/'
ANN    = '/Users/pdealcan/Documents/code/mmbb/processing/beat_annotation/'


def annotations(stim):
    bpms = pd.read_csv(ANN + 'bpms/' + stim + '.txt').TIME.values
    tc   = pd.read_csv(ANN + 'tempoChanges/' + stim + '.txt').TIME.values * 1000
    bt   = pd.read_csv(ANN + 'beat_times/' + stim + '.txt').TIME.values * 1000
    if len(tc) + 1 != len(bpms):
        raise ValueError(f'tempo changes and bpms do not match for {stim}')
    return bpms, tc, bt


def row_for(fe, silence, ids, bpms):
    r = {}
    if silence:
        r['rms'] = fe['rms'][0]                      # MATLAB writes a scalar here
    else:
        for i in range(3):
            r[f'rms_{i+1}'] = fe['rms'][i]
    for name in ['strength', 'periodVal', 'ed']:
        for i in range(3):
            r[f'{name}_{i+1}'] = fe[name][i]
    for name in ['phaseConsistency', 'proportion']:
        if silence:
            for i in range(3):
                r[f'{name}_{i+1}'] = np.nan
        else:
            for s in range(3):
                arr = np.atleast_1d(fe[name][s])
                if arr.size == 1:
                    arr = np.repeat(arr, 3)
                for l in range(3):
                    r[f'{name}_{s+1}_{l+1}'] = arr[l]
    r.update(ids)
    for i in range(3):
        r[f'originalbpm_{i+1}'] = np.nan if silence else bpms[i]
    return r


def main(clear=True):
    if clear and os.path.isdir(TEMP):
        shutil.rmtree(TEMP)
    os.makedirs(TEMP, exist_ok=True)
    written = skipped = 0
    for k, f in enumerate(sorted(glob.glob(SLICED + '*.csv')), start=1):
        df = pd.read_csv(f)
        if len(df) <= 5:                             # run.m: height(df) > 5
            skipped += 1
            continue
        stim = str(df.stimulus.iloc[0]).replace('.wav', '')
        accel = df[['t', 'x', 'y', 'z']].apply(pd.to_numeric, errors='coerce').values.astype(float)
        accel = accel[~np.isnan(accel[:, 1:4]).any(1)]     # run.m:44 — x/y/z only
        if len(accel) < 2 or np.isnan(accel).all(axis=0).any():
            skipped += 1
            continue
        if not np.isfinite(accel[[0, -1], 0]).all() or accel[-1, 0] <= accel[0, 0]:
            skipped += 1
            continue
        silence = 'silence' in stim
        try:
            if silence:
                trial, bpms = MovementTrial(accel), None
            else:
                bpms, tc, bt = annotations(stim)
                trial = MovementTrial(accel, tc, bpms, bt)
            fe = trial.features()
        except FileNotFoundError:
            skipped += 1
            continue
        ids = dict(userID=df.userID.iloc[0], studyID=df.studyID.iloc[0],
                   stimulus=stim, startDateJATOS=df.startDateJATOS.iloc[0])
        pd.DataFrame([row_for(fe, silence, ids, bpms)]).to_csv(
            os.path.join(TEMP, f'table_{k:04d}.csv'), index=False)
        written += 1
    print(f'[movement] wrote {written} tables to {TEMP} ({skipped} files skipped)')


if __name__ == '__main__':
    main()
