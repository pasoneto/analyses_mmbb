"""Regression test: the Python port still reproduces MATLAB's stored output.

Run after any change to movement.py / tap.py / matlab_compat.py:
    python3 test_equivalence.py

Compares against golden_master_matlab/, which holds MATLAB's own output. Thresholds
below are the measured agreement, not aspirations — the two known shortfalls are
degenerate inputs documented in README.md. Any regression trips a threshold.
"""
import subprocess, sys, re

# feature -> (minimum % of values matching MATLAB to within 1e-9 relative)
EXPECTED = {
    'movement': {'ed': 100.0, 'strength': 100.0, 'periodVal': 100.0, 'rms': 100.0,
                 'proportion': 100.0, 'phaseConsistency': 99.0},
    'tap': {'itic': 100.0, 'ordc': 100.0, 'angc': 100.0, 'bpmc': 100.0,
            'confidencec': 100.0, 'metric_levelc': 100.0, 'varc': 99.8, 'driftc': 99.5},
}

failures = []
for battery, expected in EXPECTED.items():
    out = subprocess.run([sys.executable, f'verify_{battery}.py'],
                         capture_output=True, text=True).stdout
    got = {}
    for line in out.splitlines():
        m = re.match(r'\s*(\w+)\s+(\d+)\s+([\d.]+)%', line)
        if m:
            got[m.group(1)] = float(m.group(3))
    print(f'\n{battery}:')
    for feat, floor in expected.items():
        actual = got.get(feat)
        if actual is None:
            failures.append(f'{battery}.{feat}: not reported'); print(f'  {feat:18s} MISSING'); continue
        ok = actual >= floor
        print(f'  {feat:18s} {actual:6.1f}%  (floor {floor:.1f}%)  {"ok" if ok else "REGRESSION"}')
        if not ok:
            failures.append(f'{battery}.{feat}: {actual:.1f}% < {floor:.1f}%')

print()
if failures:
    print('FAILED:'); [print('  ' + f) for f in failures]; sys.exit(1)
print('All features match MATLAB within the documented tolerances.')
