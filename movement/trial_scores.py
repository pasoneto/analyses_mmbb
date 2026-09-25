"""Movement features at TRIAL level (no per-participant aggregation).

Mirrors calculate_scores.py exactly - same five features, same filters, same
transformations - but stops aggregating at the trial instead of the participant.

A trial is one stimulus presentation: (userID, studyID, stimulus, startDateJATOS).
startDateJATOS IS part of the key here: in the movement data it is per-trial, and
a few participants saw the same stimulus more than once (45 pairs twice, 15 three
times), which are genuinely separate trials.

Segments within a trial are still averaged - that is what makes a trial score a
trial score. Output is long format, one row per (trial, feature).

NO condition filtering is applied. calculate_scores.py restricts some features to
particular conditions (and one of those filters, `dance_type != "silence"`, is a
no-op: no row carries that value, so self_paced leaks into avg_period_conf). Here
every feature is emitted for every trial it exists on, with `dance_type` labelled,
so the filtering decision belongs to the analysis rather than to this script.
Filter with e.g. `d[d.dance_type == "free_dance"]`.

`is_dead` flags trials whose raw accelerometer carried no usable signal (see
trial_qc.py). These are device/permission failures, not quiet movement, and should
be excluded from analysis: `d[~d.is_dead]`.
"""
import pandas as pd
import numpy as np

IN = "/Users/pdealcan/Documents/data/processed/stage2/movement_features.csv"
QC = "/Users/pdealcan/Documents/data/processed/stage2/movement_trial_qc.csv"
OUT = "/Users/pdealcan/Documents/data/processed/final_features/movement_trial.csv"

df = pd.read_csv(IN, low_memory=False)
df.rename(columns={"metric_level": "metric_level_proportions",
                   "feature": "sub_item", "value": "score"}, inplace=True)
df["score"] = pd.to_numeric(df["score"], errors="coerce")

TRIAL = ["userID", "studyID", "stimulus", "startDateJATOS"]

def collapse(d, name):
    """Average segments within a trial, keeping trial identity."""
    out = (d.groupby(TRIAL + ["dance_type"])["score"]
             .agg(score="mean", n_segments="size")
             .reset_index())
    out["sub_item"] = name
    return out

##### BPM accuracy
# Tempo accuracy as the difference between the performed bpm and the bpm of the
# closest metric level.
bpm = df[(df["sub_item"] == "periodVal") & (df["stimulus"] != "silence")].copy()
bpm["bpm_metric_level_performed"] = bpm.apply(
    lambda row: min([row["originalbpm"]/2, row["originalbpm"], row["originalbpm"]*2],
                    key=lambda t: abs(row["score"] - t))
    if pd.notnull(row["score"]) and pd.notnull(row["originalbpm"]) else None,
    axis=1,
)
bpm["score"] = np.abs(bpm["score"] - bpm["bpm_metric_level_performed"])
bpm = collapse(bpm, "tempo_accuracy")

##### Effective dimensionality
ed = collapse(df[df["sub_item"] == "ed"], "ed")

##### RMS
rms = collapse(df[df["sub_item"] == "rms"], "rms")

##### Phase consistency
DEDUP = ["userID", "studyID", "stimulus", "startDateJATOS", "sub_item", "score",
         "bpm_segment", "metric_level_proportions", "dance_type", "originalbpm"]
phase = (df[df["sub_item"] == "phaseConsistency"]
         .drop_duplicates(subset=DEDUP, keep="first").reset_index(drop=True))
# Highest phase consistency across metric levels, within each segment. The trial
# is part of the key so segments from different stimuli are never compared.
phase = phase.loc[
    phase.groupby(TRIAL + ["bpm_segment"])["score"].idxmax()
].reset_index(drop=True)
phase = collapse(phase, "phase_sync")

##### Periodicity strength
strength = (df[df["sub_item"] == "strength"]
            .drop_duplicates(subset=DEDUP, keep="first").reset_index(drop=True))
strength = collapse(strength, "period_conf")

out = pd.concat([bpm, ed, rms, phase, strength], ignore_index=True)
out["questionnaire"] = "movement"
# Song identity without the counterbalanced tempo-order permutation, so the same
# song can be grouped across participants.
out["song"] = (out["stimulus"].str.replace(r"__stretchfactor__.*", "", regex=True)
                              .str.replace("name__", "", regex=False))
# Attach per-trial quality flags from trial_qc.py (raw-signal based, so a trial
# with a dead accelerometer is flagged regardless of what MATLAB computed for it).
import os
if os.path.exists(QC):
    qc = pd.read_csv(QC)[["userID", "studyID", "startDateJATOS", "stimulus",
                          "accel_rms", "is_dead"]]
    n0 = len(out)
    out = out.merge(qc, on=["userID", "studyID", "startDateJATOS", "stimulus"], how="left")
    assert len(out) == n0, "QC merge changed row count"
    out["is_dead"] = out["is_dead"].fillna(False)
else:
    out["accel_rms"], out["is_dead"] = float("nan"), False

out = out[["userID", "studyID", "startDateJATOS", "stimulus", "song", "dance_type",
           "questionnaire", "sub_item", "score", "n_segments", "accel_rms", "is_dead"]]
out = out.sort_values(["userID", "studyID", "sub_item", "stimulus"]).reset_index(drop=True)
out.to_csv(OUT, index=False)

print(f"Wrote {len(out)} trial-level rows -> {OUT}")
print(f"  participants: {out.groupby(['userID','studyID']).ngroups}")
print(f"  trials:       {out.groupby(TRIAL).ngroups}")
print(out.groupby("sub_item").size().to_string())
matched = out["accel_rms"].notna().mean()
print(f"  QC matched: {matched*100:.1f}% of rows | flagged dead: {int(out.is_dead.sum())} rows"
      f" ({out[out.is_dead].groupby(TRIAL).ngroups} trials)")
