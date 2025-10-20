import pandas as pd
import numpy as np

df = pd.read_csv("/Users/pdealcan/Documents/data/processed/stage2/movement_features.csv")

df.rename(columns={
    "metric_level": "metric_level_proportions",
    "feature":"sub_item",
    "value":"score"
}, inplace=True)

df["questionnaire"] = "movement"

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

bpm = (
    bpm.groupby(["userID", "studyID", "startDateJATOS"])["diff_bpm"]
        .mean()
        .reset_index(name="tempo_accuracy")
)

#Effective dimensionality for free dance
#Average ED in BPM across 3 segments
ed = df[(df["sub_item"] == "ed") & (df["dance_type"] == "free_dance")]
ed['score'] = pd.to_numeric(ed['score'], errors='coerce')
ed = (
    ed.groupby(["userID", "studyID"])["score"] #Check in future if startDateJATOS has implications
        .mean()
        .reset_index(name="avg_ed_freedance")
)

#AVERAGE RMS
#Average RMS for free dance
rms = df[(df["sub_item"] == "rms") & (df["dance_type"] == "free_dance")]
rms['score'] = pd.to_numeric(rms['score'], errors='coerce')
rms = (
    rms.groupby(["userID", "studyID"])["score"] #Check in future if startDateJATOS has implications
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
df.to_csv("/Users/pdealcan/Documents/data/processed/final_features/movement.csv")

#periodVal CHECK
#ED CHECK
#rms CHECK
#phaseConsistency CHECK
#strength CHECK
