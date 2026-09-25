import pandas as pd
import numpy as np

# --- Load datasets ---
adaptive = pd.read_csv("/Users/pdealcan/Documents/data/processed/stage2/processed_emotion_adaptive.csv")
old = pd.read_csv("/Users/pdealcan/Documents/data/processed/stage2/processed_emotion_old.csv")

df = pd.concat([adaptive, old], ignore_index=True)

df = df[~df["userID"].isin(["test_01", "test_02", "test_03", "m12_100"])]

# Clean up stimulus to bare number (e.g. "052")
df["stimulus"] = df["stimulus"].str.replace(".mp3", "", regex=False).str.split("/").str[-1]

# Keep a copy of the wide per-rating table for the deviation-score computation
raw = df.copy()

# Melt all rating columns into long format
rating_cols = [c for c in ["valence", "arousal", "strength", "like", "familiar"] if c in df.columns]

df = df.melt(
    id_vars=["userID", "studyID", "startDateJATOS", "stimulus"],
    value_vars=rating_cols,
    var_name="rating",
    value_name="score"
)

df = df.dropna(subset=["score"])

df["sub_item"] = df["stimulus"] + "_" + df["rating"]
df["questionnaire"] = "emotion"

df = df[["userID", "studyID", "startDateJATOS", "sub_item", "score", "questionnaire"]]

df.to_csv("/Users/pdealcan/Documents/data/processed/final_features/emotion2.csv", index=False)


# --------------------------------------------------------------------------
# PAM deviation scores (one value per participant, per dimension)
#
# For each stimulus, compute the mean and std of the rating across all
# participants. For valence and arousal separately, each participant's score
# is the MEAN ABSOLUTE Z-SCORE of their ratings relative to the per-stimulus
# distribution:
#     z_{p,s} = (rating_{p,s} - mean_s) / std_s
#     deviation_score_{p} = mean_s |z_{p,s}|
# Low score  = rates like the consensus (normative / typical perception).
# High score = idiosyncratic ratings that deviate from the group.
# --------------------------------------------------------------------------
def deviation_scores(raw, dims=("valence", "arousal")):
    out = []
    for dim in dims:
        if dim not in raw.columns:
            continue
        sub = raw[["userID", "studyID", "stimulus", dim]].dropna(subset=[dim]).copy()
        stats = sub.groupby("stimulus")[dim].agg(mean="mean", std="std")
        sub = sub.join(stats, on="stimulus")
        sub = sub[sub["std"] > 0]  # guard against zero-variance stimuli
        sub["absz"] = ((sub[dim] - sub["mean"]) / sub["std"]).abs()
        pp = sub.groupby(["userID", "studyID"])["absz"].mean().reset_index()
        pp = pp.rename(columns={"absz": "score"})
        pp["sub_item"] = f"deviation_score_{dim}"
        out.append(pp[["userID", "studyID", "sub_item", "score"]])
    res = pd.concat(out, ignore_index=True)
    res["questionnaire"] = "emotion"
    return res


dev = deviation_scores(raw, dims=("valence", "arousal"))
dev.to_csv("/Users/pdealcan/Documents/data/processed/final_features/emotion2_deviation.csv", index=False)
