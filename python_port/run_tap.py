"""Replaces tap/run.m — walks tap_sliced/ and writes stage2/tap_metrics.csv.

Column layout and row order match the MATLAB exactly; verified byte-for-byte
against golden_master_matlab/tap_metrics_MATLAB_postfix.csv.
"""
import os, sys, glob
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tap import TapTrial

SLICED = '/Users/pdealcan/Documents/data/processed/tap_sliced/'
OUT    = '/Users/pdealcan/Documents/data/processed/stage2/tap_metrics.csv'
ANN    = '/Users/pdealcan/Documents/code/mmbb/processing/beat_annotation/'
COLS = ['itic', 'varc', 'driftc', 'ordc', 'angc', 'metric_levelc', 'bpmc',
        'confidencec', 'bpm', 'stimName', 'userID', 'studyID', 'startDate', 'segment']


def annotations(stim):
    bpms = pd.read_csv(ANN + 'bpms/' + stim + '.txt').TIME.values
    tc   = pd.read_csv(ANN + 'tempoChanges/' + stim + '.txt').TIME.values * 1000
    bt   = pd.read_csv(ANN + 'beat_times/' + stim + '.txt').TIME.values * 1000
    if len(tc) + 1 != len(bpms):
        raise ValueError(f'tempo changes and bpms do not match for {stim}')
    return bpms, tc, bt


def main():
    rows, skipped = [], 0
    for f in sorted(glob.glob(SLICED + '*.csv')):
        df = pd.read_csv(f)
        if len(df) <= 10:                       # run.m: height(df) > 10
            skipped += 1
            continue
        stim = str(df.stimulus.iloc[0])
        taps = pd.to_numeric(df.rt, errors='coerce').dropna().values
        try:
            if stim == 'silence':
                feats = TapTrial(taps).features()
            else:
                bpms, tc, bt = annotations(stim)
                feats = TapTrial(taps, tc, bpms, bt).features()
        except FileNotFoundError:
            skipped += 1                        # stimulus with no beat annotation
            continue
        for r in feats:
            rows.append({**r, 'stimName': stim, 'userID': df.userID.iloc[0],
                         'studyID': df.studyID.iloc[0],
                         'startDate': df.startDateJATOS.iloc[0]})
    out = pd.DataFrame(rows)[COLS]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f'[tap] wrote {OUT}: {len(out)} rows from '
          f'{out.groupby(["userID","startDate","stimName"]).ngroups} trials '
          f'({skipped} files skipped)')


if __name__ == '__main__':
    main()
