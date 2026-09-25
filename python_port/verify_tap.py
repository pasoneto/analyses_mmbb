"""Verify tap.py against the stored pre-fix MATLAB output."""
import sys, glob, os
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tap import TapTrial

SLICED = '/Users/pdealcan/Documents/data/processed/tap_sliced/'
GOLD   = '/Users/pdealcan/Documents/data/processed/golden_master_matlab/tap_metrics_MATLAB_postfix.csv'
ANN    = '/Users/pdealcan/Documents/code/mmbb/processing/beat_annotation/'

g = pd.read_csv(GOLD, low_memory=False)
g['userID'] = g.userID.astype(str); g['stimName'] = g.stimName.astype(str)

rows, skipped = [], 0
files = sorted(glob.glob(SLICED + '*.csv'))
for f in files:
    d = pd.read_csv(f)
    if not len(d): skipped += 1; continue
    taps = pd.to_numeric(d.rt, errors='coerce').dropna().values
    if len(taps) < 2: skipped += 1; continue
    stim = str(d.stimulus.iloc[0])
    try:
        if stim == 'silence':
            tr = TapTrial(taps)
        else:
            bpms = pd.read_csv(ANN + 'bpms/' + stim + '.txt').TIME.values
            tc   = pd.read_csv(ANN + 'tempoChanges/' + stim + '.txt').TIME.values * 1000
            bt   = pd.read_csv(ANN + 'beat_times/' + stim + '.txt').TIME.values * 1000
            if len(tc) + 1 != len(bpms): skipped += 1; continue
            tr = TapTrial(taps, tc, bpms, bt)
        fe = tr.features()
    except Exception:
        skipped += 1; continue
    for r in fe:
        rows.append({**r, 'userID': str(d.userID.iloc[0]),
                     'startDate': d.startDateJATOS.iloc[0], 'stimName': stim})

P = pd.DataFrame(rows)
print(f'files: {len(files)}   skipped: {skipped}   python rows: {len(P)}')

J = g.merge(P, on=['userID', 'startDate', 'stimName', 'segment'], suffixes=('_m', '_p'), how='inner')
print(f'matched rows: {len(J)}\n')
print(f'{"metric":16s}{"n":>8s}{"exact <1e-9":>14s}{"max rel.diff":>15s}')
for c in ['itic', 'varc', 'driftc', 'ordc', 'angc', 'bpmc', 'confidencec']:
    s = J[[c + '_m', c + '_p']].apply(pd.to_numeric, errors='coerce').dropna()
    if not len(s): print(f'{c:16s}{0:8d}{"-":>14s}{"-":>15s}'); continue
    denom = s[c + '_m'].abs().clip(lower=1e-12)
    rel = (s[c + '_m'] - s[c + '_p']).abs() / denom
    print(f'{c:16s}{len(s):8d}{(rel<1e-9).mean()*100:13.1f}%{rel.max():15.2e}')
m = J[['metric_levelc_m', 'metric_levelc_p']].dropna()
agree = (m.metric_levelc_m.astype(str) == m.metric_levelc_p.astype(str)).mean() * 100
print(f'{"metric_levelc":16s}{len(m):8d}{agree:13.1f}%{"(label)":>15s}')
