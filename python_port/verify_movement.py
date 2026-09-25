"""Verify movement.py against stage2/movement_features.csv (stored MATLAB output)."""
import sys, glob, os, re
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from movement import MovementTrial

SLICED = '/Users/pdealcan/Documents/data/processed/movement_sliced/'
GOLD   = '/Users/pdealcan/Documents/data/processed/golden_master_matlab/movement_features_MATLAB.csv'
ANN    = '/Users/pdealcan/Documents/code/mmbb/processing/beat_annotation/'

g = pd.read_csv(GOLD, low_memory=False)
g['value'] = pd.to_numeric(g.value, errors='coerce')
g['userID'] = g.userID.astype(str)

rows, skipped = [], 0
files = sorted(glob.glob(SLICED + '*.csv'))
for f in files:
    d = pd.read_csv(f)
    if len(d) <= 5:
        skipped += 1; continue
    a = d[['t', 'x', 'y', 'z']].apply(pd.to_numeric, errors='coerce').values.astype(float)
    a = a[~np.isnan(a[:, 1:4]).any(1)]                      # run.m:44 — x/y/z only
    if len(a) < 3 or np.isnan(a[:, 0]).all(): skipped += 1; continue
    if not np.isfinite(a[[0, -1], 0]).all() or a[-1, 0] <= a[0, 0]: skipped += 1; continue
    stim = str(d.stimulus.iloc[0]).replace('.wav', '')
    try:
        if 'silence' in stim:
            trial = MovementTrial(a)
        else:
            bpms = pd.read_csv(ANN + 'bpms/' + stim + '.txt').TIME.values
            tc   = pd.read_csv(ANN + 'tempoChanges/' + stim + '.txt').TIME.values * 1000
            bt   = pd.read_csv(ANN + 'beat_times/' + stim + '.txt').TIME.values * 1000
            if len(tc) + 1 != len(bpms): skipped += 1; continue
            trial = MovementTrial(a, tc, bpms, bt)
        fe = trial.features()
    except Exception as e:
        skipped += 1; continue
    key = dict(userID=str(d.userID.iloc[0]), startDateJATOS=d.startDateJATOS.iloc[0], stimulus=stim)
    for name in ['rms', 'strength', 'periodVal', 'ed']:
        for seg, v in enumerate(fe[name], start=1):
            rows.append({**key, 'feature': name, 'bpm_segment': seg, 'py': v})
    for name in ['phaseConsistency', 'proportion']:
        for seg, arr in enumerate(fe[name], start=1):
            arr = np.atleast_1d(arr)
            for ml, v in enumerate(arr, start=1):
                rows.append({**key, 'feature': name, 'bpm_segment': seg, 'metric_level': ml, 'py': v})

P = pd.DataFrame(rows)
print(f'files: {len(files)}   skipped: {skipped}   python values: {len(P)}')

# MATLAB writes rms once per trial (no segment); align on what the gold file actually has
res = []
for name in ['ed', 'strength', 'periodVal', 'rms']:
    G = g[g.feature == name][['userID', 'startDateJATOS', 'stimulus', 'bpm_segment', 'value']]
    Q = P[P.feature == name][['userID', 'startDateJATOS', 'stimulus', 'bpm_segment', 'py']]
    if name == 'rms':
        G = G.copy(); G['bpm_segment'] = G.bpm_segment.fillna(1.0)   # silence: written w/o a segment
    J = G.merge(Q, on=[c for c in G.columns if c != 'value'], how='inner').dropna(subset=['value', 'py'])
    rel = (J.value - J.py).abs() / J.value.abs().clip(lower=1e-12)
    res.append((name, len(J), (rel < 1e-9).mean() * 100, rel.max()))
for name in ['phaseConsistency', 'proportion']:
    G = g[g.feature == name][['userID', 'startDateJATOS', 'stimulus', 'bpm_segment', 'metric_level', 'value']]
    Q = P[P.feature == name][['userID', 'startDateJATOS', 'stimulus', 'bpm_segment', 'metric_level', 'py']]
    J = G.merge(Q, on=[c for c in G.columns if c != 'value'], how='inner').dropna(subset=['value', 'py'])
    rel = (J.value - J.py).abs() / J.value.abs().clip(lower=1e-12)
    res.append((name, len(J), (rel < 1e-9).mean() * 100, rel.max()))

print(f'\n{"feature":18s}{"n":>8s}{"exact <1e-9":>14s}{"max rel.diff":>15s}')
for name, n, pct, mx in res:
    print(f'{name:18s}{n:8d}{pct:13.1f}%{mx:15.2e}')

# dump phaseConsistency mismatches for diagnosis
G = g[g.feature=='phaseConsistency'][['userID','startDateJATOS','stimulus','bpm_segment','metric_level','value']]
Q = P[P.feature=='phaseConsistency'][['userID','startDateJATOS','stimulus','bpm_segment','metric_level','py']]
J = G.merge(Q, on=[c for c in G.columns if c!='value'], how='inner').dropna(subset=['value','py'])
rel=(J.value-J.py).abs()/J.value.abs().clip(lower=1e-12)
bad=J[rel>=1e-9]
print(f'\nphaseConsistency mismatches: {len(bad)} of {len(J)}')
if len(bad):
    print('  by metric_level:', bad.metric_level.value_counts().to_dict())
    print('  distinct trials:', bad.groupby(["userID","startDateJATOS","stimulus"]).ngroups)
    bad.to_csv('/tmp/pc_mismatch.csv', index=False)
    print(bad.head(6).to_string(index=False))
