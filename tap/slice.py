import pandas as pd

df = pd.read_csv("/Users/pdealcan/Documents/data/processed/stage2/tap_times.csv")
df["stimulus"] = df["stimulus"].replace("./songs/movementTapAudio/modifiedAudio/", "")
df["stimulus"] = df["stimulus"].str.replace("./songs/movementTapAudio/modifiedAudio/", "", regex=False)
df["stimulus"] = df["stimulus"].str.replace(".mp3", "", regex=False)

# Group by multiple columns and save each group as a separate CSV
for (user_id, start_date, stimulus, studyID), group in df.groupby(["userID", "startDateJATOS", "stimulus", "studyID"]):
    print(stimulus)
    print("#####")
    filename = f"/Users/pdealcan/Documents/data/processed/tap_sliced/user_{user_id}_{start_date}_{stimulus}_{studyID}.csv"
    group.to_csv(filename, index=False)
    print(f"Saved {filename}")
