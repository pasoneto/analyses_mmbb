import pandas as pd

df = pd.read_csv("../../../../data/processed/stage2/movement.csv")
df["stimulus"] = df["stimulus"].replace("./utils/songs/movementTapAudio/modifiedAudio/", "")
df["stimulus"] = df["stimulus"].str.replace("./utils/songs/movementTapAudio/modifiedAudio/", "", regex=False)
df["stimulus"] = df["stimulus"].str.replace(".mp3", "", regex=False)

# Group by multiple columns and save each group as a separate CSV
for (user_id, start_date, stimulus), group in df.groupby(["userID", "startDateJATOS", "stimulus"]):
    print(stimulus)
    print("#####")
    filename = f"../../../../data/processed/movement_sliced/user_{user_id}_{start_date}_{stimulus}.csv"
    group.to_csv(filename, index=False)
    print(f"Saved {filename}")
