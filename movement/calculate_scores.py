import os
import pandas as pd
import numpy as np

df = pd.read_csv("/Users/pdealcan/Documents/data/processed/stage2/movement_features.csv")

df.rename(columns={
    "metric_level": "metric_level_proportions",
    "feature":"sub_item",
    "value":"score"
}, inplace=True)

df["questionnaire"] = "movement"

# Exclude trials whose accelerometer returned no usable signal. These are device
# or permission failures, not quiet movement (six participants have every trial
# flagged), and they otherwise enter every feature below. See trial_qc.py.
_QC = "/Users/pdealcan/Documents/data/processed/stage2/movement_trial_qc.csv"
if os.path.exists(_QC):
    _qc = pd.read_csv(_QC)[["userID", "studyID", "startDateJATOS", "stimulus", "is_dead"]]
    _key = ["userID", "studyID", "startDateJATOS", "stimulus"]
    assert not _qc.duplicated(_key).any(), "movement_trial_qc.csv has duplicate trial keys"
    _n0 = len(df)
    df = df.merge(_qc, on=_key, how="left")
    assert len(df) == _n0, "QC merge changed row count"
    _dead = df["is_dead"].fillna(False).astype(bool)
    print(f"Excluding {_dead.sum()} rows from "
          f"{df.loc[_dead, _key].drop_duplicates().shape[0]} dead trials")
    df = df[~_dead].drop(columns="is_dead")
else:
    print("WARNING: no movement_trial_qc.csv - dead trials NOT excluded")

#Handle on the trial-level source, kept because `df` is reassigned to the merged
#per-participant scores at the end of this script.
session_src = df[["userID", "studyID", "startDateJATOS"]].copy()

##### BPM accuracy
#Tempo accuracy as the difference between the performed bpm and the bpm of the closest metric level
bpm = df[(df["sub_item"] == "periodVal") & (df["stimulus"] != "silence")]

#Find closest metric level performed (Add to MATLAB later)
bpms_reference = [80, 100, 133]
bpm['score'] = pd.to_numeric(bpm['score'], errors='coerce')
bpm['bpm_metric_level_performed'] = bpm.apply(
    lambda row: min(
        [row['originalbpm'] / 2, row['originalbpm'], row['originalbpm'] * 2],
        key=lambda t: abs(row['score'] - t)
    ) if pd.notnull(row['score']) and pd.notnull(row['originalbpm']) else None,
    axis=1
)
bpm["diff_bpm"] = np.abs(bpm["score"]-bpm["bpm_metric_level_performed"])

#Group by participant only. In the movement data every trial carries its own
#startDateJATOS (386/468 participants have one per trial), so including it in the
#key left one row per trial instead of one per participant.
bpm = (
    bpm.groupby(["userID", "studyID"])["diff_bpm"]
        .mean()
        .reset_index(name="tempo_accuracy")
)

#Effective dimensionality for free dance
#Average ED in BPM across 3 segments
ed = df[(df["sub_item"] == "ed") & (df["dance_type"] == "free_dance")]
ed['score'] = pd.to_numeric(ed['score'], errors='coerce')
ed = (
    ed.groupby(["userID", "studyID"])["score"] #startDateJATOS deliberately excluded: per-trial here, not per-session
        .mean()
        .reset_index(name="avg_ed_freedance")
)

#AVERAGE RMS
#Average RMS for free dance
rms = df[(df["sub_item"] == "rms") & (df["dance_type"] == "free_dance")]
rms['score'] = pd.to_numeric(rms['score'], errors='coerce')
rms = (
    rms.groupby(["userID", "studyID"])["score"] #startDateJATOS deliberately excluded: per-trial here, not per-session
        .mean()
        .reset_index(name="avg_rms_freedance")
)

#Phase consistency
#Average phase consistency for trials with stimulus
phase = df[(df["sub_item"] == "phaseConsistency") & (df["dance_type"] != "silence")]
phase = phase.drop_duplicates( subset=[ 'userID', 'studyID', 'stimulus', 'startDateJATOS', 'sub_item', 'score', 'bpm_segment', 'metric_level_proportions', 'dance_type', 'originalbpm' ], keep='first' ).reset_index(drop=True)
phase['score'] = pd.to_numeric(phase['score'], errors='coerce')

#Get highest performed phase consistency (across all metric levels)
phase = phase.loc[
    phase.groupby(['userID', 'startDateJATOS', 'bpm_segment'])['score'].idxmax()
].reset_index(drop=True)

phase = (
    phase.groupby(["userID", "studyID"])["score"]
        .mean()
        .reset_index(name="avg_phase_sync")
)

#Periodicity strength
#Average periodicity strength per participant, for trials with stimulus
strength = df[(df["sub_item"] == "strength") & (df["dance_type"] != "silence")]
strength = strength.drop_duplicates( subset=[ 'userID', 'studyID', 'stimulus', 'startDateJATOS', 'sub_item', 'score', 'bpm_segment', 'metric_level_proportions', 'dance_type', 'originalbpm' ], keep='first' ).reset_index(drop=True)
strength['score'] = pd.to_numeric(strength['score'], errors='coerce')

strength = (
    strength.groupby(["userID", "studyID"])["score"]
        .mean()
        .reset_index(name="avg_period_conf")
)

#Bind everything together
all_metrics = [bpm, ed, rms, phase, strength]
metric_names = ["tempo_accuracy", "avg_ed_freedance", "avg_rms_freedance", "avg_phase_sync", "avg_period_conf"]
for k, n in zip(all_metrics, metric_names):
    k.rename(columns={n :"score"}, inplace=True)
    k["sub_item"] = n

df = pd.concat(all_metrics)
df["questionnaire"] = "movement"

#Attach the session timestamp as METADATA, never as a group key. Scores are one
#per (userID, studyID) by design, but friendsStrangers_behavioral_dedup.py re-keys
#duplicate registrations onto one canonical userID, which makes two rows collide.
#It resolves that by keeping the latest session, which needs a startDateJATOS
#column to exist. Taken per original userID, before any re-keying.
_session = (
    session_src.groupby(["userID", "studyID"])["startDateJATOS"]
      .max()
      .reset_index()
)
df = df.merge(_session, on=["userID", "studyID"], how="left")

df.to_csv("/Users/pdealcan/Documents/data/processed/final_features/movement.csv")

print("Finished calculating scores for movement")
#periodVal CHECK
#ED CHECK
#rms CHECK
#phaseConsistency CHECK
#strength CHECK
