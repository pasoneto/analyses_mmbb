import glob
import os

import pandas as pd

OUTDIR = "/Users/pdealcan/Documents/data/processed/tap_sliced"

# Clear stale slices first. run.m reads this whole directory, so a leftover file
# from an older export is processed as if it were current and becomes a phantom
# duplicate trial. The movement pipeline had exactly this problem: 15 stale files
# duplicated 686 feature rows before slice.py was made to clear its output.
os.makedirs(OUTDIR, exist_ok=True)
_stale = glob.glob(f"{OUTDIR}/*.csv")
for _f in _stale:
    os.remove(_f)
print(f"Cleared {len(_stale)} previously sliced files from {OUTDIR}")

df = pd.read_csv("/Users/pdealcan/Documents/data/processed/stage2/tapping.csv")
df["stimulus"] = df["stimulus"].replace("./songs/movementTapAudio/modifiedAudio/", "")
df["stimulus"] = df["stimulus"].str.replace("./songs/movementTapAudio/modifiedAudio/", "", regex=False)
df["stimulus"] = df["stimulus"].str.replace(".mp3", "", regex=False)

# Group by multiple columns and save each group as a separate CSV
for (user_id, start_date, stimulus, studyID), group in df.groupby(["userID", "startDateJATOS", "stimulus", "studyID"]):
    print(stimulus)
    print("#####")
    filename = f"{OUTDIR}/user_{user_id}_{start_date}_{stimulus}_{studyID}.csv"
    group.to_csv(filename, index=False)
    print(f"Saved {filename}")

print("Finished slicing for tap")
