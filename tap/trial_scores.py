"""Tapping features at TRIAL level (no per-participant aggregation).

Mirrors calculate_scores.py - same six features, same transformations - but stops
aggregating at the trial instead of the participant.

A trial is one stimulus presentation: (userID, studyID, startDate, stimName).
Unlike the movement data, startDate here IS a session key (674 sessions across 618
participants), so repeat sessions stay separate rather than becoming extra trials.

Segments within a trial are averaged. NO condition filtering is applied:
calculate_scores.py restricts some features to particular stimuli, but at trial
level `condition` is a column, so that decision belongs to the analysis.

`valid_iti` flags trials with no usable inter-tap interval. These are degenerate
(too few taps), and MATLAB still emits a Kuramoto value for them - ordc lands near
1.0, which is the maximum. Six such trials are enough to lift the metronome-vs-music
Pearson correlation for phase_sync from 0.15 to 0.57, so filter on this column or
use rank statistics.
"""
import pandas as pd
import numpy as np

IN = "/Users/pdealcan/Documents/data/processed/stage2/tap_metrics.csv"
OUT = "/Users/pdealcan/Documents/data/processed/final_features/tap_trial.csv"

df = pd.read_csv(IN, low_memory=False)
for c in ["itic", "varc", "driftc", "ordc", "angc", "confidencec", "bpmc"]:
    df[c] = pd.to_numeric(df[c], errors="coerce")

df["condition"] = np.select(
    [df.stimName == "silence", df.stimName.str.contains("metronome", na=False)],
    ["silence", "metronome"], "music")

# Same definitions as calculate_scores.py, per segment.
df["tempo_accuracy"] = (60000/df.itic - df.bpmc).abs()
df["variability"]    = df.varc
df["drift"]          = df.driftc
df["phase_sync"]     = df.ordc
df["period_conf"]    = df.confidencec
df["offset"]         = df.angc.abs()
FEATS = ["tempo_accuracy", "variability", "drift", "phase_sync", "period_conf", "offset"]

TRIAL = ["userID", "studyID", "startDate", "stimName"]
g = df.groupby(TRIAL + ["condition"])
out = g[FEATS].mean().reset_index()
out["n_segments"] = g.size().values
out["valid_iti"] = g.itic.apply(lambda s: s.notna().any()).values

out = out.melt(id_vars=TRIAL + ["condition", "n_segments", "valid_iti"],
               value_vars=FEATS, var_name="sub_item", value_name="score")
out = out.dropna(subset=["score"])
out["questionnaire"] = "rhythm"
out = out.rename(columns={"startDate": "startDateJATOS", "stimName": "stimulus"})
out["song"] = (out["stimulus"].str.replace(r"__stretchfactor__.*", "", regex=True)
                              .str.replace("name__", "", regex=False))
out = out[["userID", "studyID", "startDateJATOS", "stimulus", "song", "condition",
           "questionnaire", "sub_item", "score", "n_segments", "valid_iti"]]
out = out.sort_values(["userID", "studyID", "sub_item", "stimulus"]).reset_index(drop=True)
out.to_csv(OUT, index=False)

print(f"Wrote {len(out)} trial-level rows -> {OUT}")
print(f"  participants: {out.groupby(['userID','studyID']).ngroups}")
print(f"  trials:       {out.groupby(['userID','studyID','startDateJATOS','stimulus']).ngroups}")
print(f"  trials failing valid_iti: {(~out.valid_iti).groupby(out.stimulus).sum().sum()}")
print(out.groupby(['sub_item','condition']).size().unstack(fill_value=0).to_string())
