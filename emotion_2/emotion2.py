import pandas as pd
import numpy as np

# --- Load datasets ---
adaptive = pd.read_csv("/Users/pdealcan/Documents/data/processed/stage2/processed_emotion_adaptive.csv")
old = pd.read_csv("/Users/pdealcan/Documents/data/processed/stage2/processed_emotion_old.csv")

# Combine rows
df = pd.concat([adaptive, old], ignore_index=True)

# Filter out unwanted user IDs
df = df[~df["userID"].isin(["test_01", "test_02", "test_03", "m12_100"])]

print(df.columns)
# Load normative dataset
normative = pd.read_csv("/Users/pdealcan/Documents/data/film_soundtrack/mean_ratings_set2.csv")

# Clean up stimulus column
df["stimulus"] = df["stimulus"].str.replace(".mp3", "", regex=False)
df["stimulus"] = df["stimulus"].str.split("/").str[-1]

# Format the Number column in normative dataset (like sprintf("%03d"))
normative["Number"] = normative["Number"].apply(lambda x: f"{int(x):03d}")

# --- Merge and check if no data lost ---
df = df.merge(normative, left_on="stimulus", right_on="Number", how="inner")

df.rename(columns={
    "Valence": "valence_normative",
    "Energy": "energy_normative",
    "Tension": "tension_normative"
}, inplace=True)

# Normalize valence and valence_normative within each userID
def minmax(series):
    return (series - series.min()) / (series.max() - series.min())

#Only valence for now, because don't know how to calculate difference between energy and tension, with arousal
df["valence"] = df["valence"].transform(minmax)
df["valence_normative"] = df["valence_normative"].transform(minmax)

df["valence_diff"] = 1-(df["valence"] - df["valence_normative"]).abs()

df = (
    df.groupby(["userID", "studyID", "startDateJATOS"])["valence_diff"]
      .mean()
      .reset_index(name="score")
)

df["sub_item"] = "emotion2"
df["questionnaire"] = "emotion"

df.to_csv("/Users/pdealcan/Documents/data/processed/final_features/emotion2.csv")
