import pandas as pd
import numpy as np

df = pd.read_csv("/Users/pdealcan/Documents/data/processed/stage2/tap_metrics.csv")

#df["studyID"] = "temporary"
print(df["studyID"].unique())
id_vars = ['metric_levelc', 'bpmc', 'bpm', 'stimName', 'userID', 'startDate', 'segment', 'studyID']
value_vars = ['itic', 'varc', 'driftc', 'ordc', 'angc', 'confidencec']

#Convert inter tap interval to BPM
df["itic"] = 60000/df["itic"]

df = pd.melt(df, id_vars=id_vars, value_vars=value_vars)
df.rename(columns={
    "metric_levelc": "metric_level_performed",
    "bpmc": "bpm_metric_level_performed",
    "startDate": "startDateJATOS",
    "bpm": "bpm_original",
    "variable":"sub_item",
    "value":"score"
}, inplace=True)

df["questionnaire"] = "rhythm"

#BPM accuracy
#Tempo accuracy as the difference between the performed bpm and the bpm of the closest metric level
bpm = df[(df["sub_item"] == "itic") & (df["stimName"] != "silence")]
bpm["diff_bpm"] = np.abs(bpm["score"]-bpm["bpm_metric_level_performed"])
bpm = (
    bpm.groupby(["userID", "studyID", "startDateJATOS"])["diff_bpm"]
      .mean()
      .reset_index(name="tempo_accuracy")
)

#BPM variability
#Average variability in BPM across 3 segments, calculated as the inter - quantile - interval of ITIs.
var = df[df["sub_item"] == "varc"]
var = (
    var.groupby(["userID", "studyID", "startDateJATOS"])["score"]
      .mean()
      .reset_index(name="avg_variability")
)

#Drift in self-paced only for silence trials
#drift in self-paced tapping.
drift = df[(df["sub_item"] == "driftc") & (df["stimName"] == "silence")]

drift = (
    drift.groupby(["userID", "studyID", "startDateJATOS"])["score"]
      .mean()
      .reset_index(name="avg_drift")
)

#Phase locking
#Average phase synchrony for trials with songs
phase = df[(df["sub_item"] == "ordc") & (df["stimName"] != "silence")]
phase = (
    phase.groupby(["userID", "studyID", "startDateJATOS"])["score"]
      .mean()
      .reset_index(name="avg_phase_sync")
)

#Periodicity confidence
#Average periodicity confidence for trials with and without music
conf = df[(df["sub_item"] == "confidencec")]
conf = (
    conf.groupby(["userID", "studyID", "startDateJATOS"])["score"]
      .mean()
      .reset_index(name="avg_period_conf")
)

#Phase offset (asynchrony)
#Mean absolute Kuramoto phase angle (angc, radians) on trials with songs.
#Lower = taps closer in phase to the beat (better alignment).
offset = df[(df["sub_item"] == "angc") & (df["stimName"] != "silence")].copy()
offset["score"] = offset["score"].abs()
offset = (
    offset.groupby(["userID", "studyID", "startDateJATOS"])["score"]
      .mean()
      .reset_index(name="avg_offset")
)

#Bind everything together
all_metrics = [bpm, var, drift, phase, conf, offset]
metric_names = ["tempo_accuracy", "avg_variability", "avg_drift", "avg_phase_sync", "avg_period_conf", "avg_offset"]
for k, n in zip(all_metrics, metric_names):
    k.rename(columns={n :"score"}, inplace=True)
    k["sub_item"] = n

df = pd.concat(all_metrics)
df["questionnaire"] = "rhythm"
df.to_csv("/Users/pdealcan/Documents/data/processed/final_features/tap.csv")

print("Finished calculating scores for tap")
#itic CHECK
#varc CHECK
#driftc CHECK
#ordc CHECK
#confidencec CHECK

