import glob
import os

import pandas as pd

OUTDIR = "/Users/pdealcan/Documents/data/processed/movement_sliced"

# Clear stale slices first. Both run.m and trial_qc.py read this whole directory,
# so a leftover file from an older export is processed as if it were current: it
# produces a second trial under the same key, and merge_features.py concatenates
# both. Fifteen such files were duplicating 686 feature rows before this was added.
os.makedirs(OUTDIR, exist_ok=True)
_stale = glob.glob(f"{OUTDIR}/*.csv")
for _f in _stale:
    os.remove(_f)
print(f"Cleared {len(_stale)} previously sliced files from {OUTDIR}")

df = pd.read_csv("/Users/pdealcan/Documents/data/processed/stage2/movement.csv")
df["stimulus"] = df["stimulus"].replace("./utils/songs/movementTapAudio/modifiedAudio/", "")
df["stimulus"] = df["stimulus"].str.replace("./utils/songs/movementTapAudio/modifiedAudio/", "", regex=False)
df["stimulus"] = df["stimulus"].str.replace(".mp3", "", regex=False)

# Group by multiple columns and save each group as a separate CSV
for (user_id, start_date, stimulus), group in df.groupby(["userID", "startDateJATOS", "stimulus"]):
    filename = f"{OUTDIR}/user_{user_id}_{start_date}_{stimulus}.csv"
    group.to_csv(filename, index=False)

print("Finished slicing for movement")
