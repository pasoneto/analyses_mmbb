"""BAT features at TRIAL level (no per-participant aggregation).

BAT has no segments - each row of stage2/bat.csv is already one trial - so this is
features.py without the groupby, plus two columns features.py currently discards.

Seven trials in FIXED order. tIndex 1 is always trainingBaseModified.mp3 and each
later tIndex maps 1:1 to one song, so song identity and serial position are
perfectly confounded: a trial that behaves differently cannot be attributed to the
song rather than to its position in the run.

features.py includes the training trial in the participant mean. It is emitted here
too, flagged with is_training, so that stays an analysis decision.

Scores are reversed as 8 - offset to match features.py, so HIGHER IS BETTER on `bat`.
nChanges and initialOffset are passed through raw.
"""
import pandas as pd
import numpy as np

IN = "/Users/pdealcan/Documents/data/processed/stage2/bat.csv"
OUT = "/Users/pdealcan/Documents/data/processed/final_features/bat_trial.csv"

df = pd.read_csv(IN, low_memory=False)
# Same de-duplication as features.py: earliest run of each trial wins.
df = df.sort_values("startDateJATOS").drop_duplicates(
    subset=["userID", "studyID", "tIndex"], keep="first")

df["is_training"] = df["batSong"] == "trainingBaseModified.mp3"
df["bat"] = 8 - pd.to_numeric(df["offset"], errors="coerce")   # higher = better
df["nChanges"] = pd.to_numeric(df["nChanges"], errors="coerce")
df["initialOffset"] = pd.to_numeric(df["initialOffset"], errors="coerce")

ID = ["userID", "studyID", "startDateJATOS", "tIndex", "batSong", "is_training"]
out = df.melt(id_vars=ID, value_vars=["bat", "nChanges", "initialOffset"],
              var_name="sub_item", value_name="score").dropna(subset=["score"])
out["questionnaire"] = "rhythm"
out["song"] = out["batSong"].str.replace(".mp3", "", regex=False)
out = out[["userID", "studyID", "startDateJATOS", "tIndex", "song", "is_training",
           "questionnaire", "sub_item", "score"]]
out = out.sort_values(["userID", "studyID", "sub_item", "tIndex"]).reset_index(drop=True)
out.to_csv(OUT, index=False)

print(f"Wrote {len(out)} trial-level rows -> {OUT}")
print(f"  participants: {out.groupby(['userID','studyID']).ngroups}")
print(f"  trials:       {out.groupby(['userID','studyID','tIndex']).ngroups}")
print(out[out.sub_item=='bat'].groupby(['tIndex','song','is_training']).size()
         .reset_index(name='n').to_string(index=False))
