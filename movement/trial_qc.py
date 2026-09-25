"""Per-trial quality control for the movement battery.

Reads the sliced accelerometer trials and flags ones with no usable signal, so
downstream features can exclude them. Runs on the raw x/y/z, independently of any
MATLAB feature, and does NOT need MATLAB.

Two signals, either of which condemns a trial:
  * accel_rms < 0.5  - the true RMS of (x,y,z), with the time column excluded.
    The healthy distribution is unimodal around 3.2; below 0.5 is a detached tail.
  * frac_zero > 0.5  - more than half the samples are exactly (0,0,0), i.e. the
    motion API was returning nothing.

These are device/permission failures more than participant behaviour: of the
~30 participants affected, several have EVERY trial flagged.

Output: stage2/movement_trial_qc.csv, one row per trial.
"""
import glob
import os
import numpy as np
import pandas as pd

SLICED = "/Users/pdealcan/Documents/data/processed/movement_sliced/*.csv"
OUT = "/Users/pdealcan/Documents/data/processed/stage2/movement_trial_qc.csv"
RMS_MIN, ZERO_MAX, MIN_SAMPLES = 0.5, 0.5, 50

rows = []
for f in glob.glob(SLICED):
    try:
        d = pd.read_csv(f, usecols=["userID", "studyID", "stimulus",
                                    "startDateJATOS", "x", "y", "z"])
    except Exception:
        continue
    if len(d) < MIN_SAMPLES:
        continue
    a = d[["x", "y", "z"]].to_numpy(dtype=float)
    rows.append({
        "userID": d.userID.iloc[0],
        "studyID": d.studyID.iloc[0],
        "startDateJATOS": d.startDateJATOS.iloc[0],
        "stimulus": str(d.stimulus.iloc[0]).replace(".wav", ""),
        "n_samples": len(d),
        "accel_rms": np.sqrt((a ** 2).sum(axis=1).mean()),
        "frac_zero": float((np.abs(a).sum(axis=1) == 0).mean()),
    })

qc = pd.DataFrame(rows)
qc["is_dead"] = (qc.accel_rms < RMS_MIN) | (qc.frac_zero > ZERO_MAX)
qc = qc.sort_values(["userID", "studyID", "stimulus"]).reset_index(drop=True)
qc.to_csv(OUT, index=False)

n = len(qc)
dead = int(qc.is_dead.sum())
per_user = qc.groupby(["userID", "studyID"]).is_dead.agg(["sum", "size"])
all_dead = int((per_user["sum"] == per_user["size"]).sum())
print(f"Wrote {n} trials -> {OUT}")
print(f"  flagged dead:              {dead} ({dead/n*100:.1f}%)")
print(f"  participants affected:     {qc[qc.is_dead].userID.nunique()}")
print(f"  participants ENTIRELY dead:{all_dead}")
print(qc.groupby(qc.stimulus.str.contains('silence').map({True:'silence',False:'stimulus'}))
        .is_dead.agg(['sum','size']).to_string())
