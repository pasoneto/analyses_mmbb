import pandas as pd
import numpy as np

#Calculates the average 8-average offset of BAT task. Outputs one value per participant. The higher the score, the better the performance

f = "/Users/pdealcan/Documents/data/processed/stage2/bat.csv"

# Load data
df = pd.read_csv(f)

# Step 1: Sort by startDateJATOS so we can keep the first occurrence of duplicates
df = df.sort_values(by="startDateJATOS")

# Step 2: Drop duplicates within each userID/studyID group, for each tIndex
df = df.drop_duplicates(subset=["userID", "studyID", "tIndex"], keep="first")

# Step 3: Calculate the averages for each userID/studyID group
summary = (
    df.groupby(["userID", "studyID"], as_index=False)
      .agg({
          "offset": "mean",
          "startDateJATOS": "min"
          #"nChanges": "mean", #Leaving that out for the moment
          #"initialOffset": "mean", #Leaving that out for the moment
      })
)
print(summary.columns)

summary = summary.melt(id_vars=['studyID', 'userID', 'startDateJATOS'], value_name='score')

summary = summary.rename(columns={'variable': 'sub_item', 'offset': 'score' })

summary["questionnaire"] = "rhythm"
summary["sub_item"] = "bat"

#Normalize because the higher the offset, the lower the score
summary["score"] = 8-summary["score"]

# Step 4: Write to directory
summary.to_csv("/Users/pdealcan/Documents/data/processed/final_features/bat.csv", index=False)

print("✅ File written successfully.")

# Trial-level scores (no per-participant aggregation)
import subprocess, os
subprocess.run(["python3", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                "trial_scores.py")], check=True)
