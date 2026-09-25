import pandas as pd
import numpy as np

f = "/Users/pdealcan/Documents/data/processed/stage2/mbema.csv"

# Load data
df = pd.read_csv(f)

# Step 3: Calculate the averages for each userID/studyID group
summary = (
    df.groupby(["userID", "studyID", "section", "startDateJATOS"], as_index=False)
      .agg({
          "correct": "mean",
      })
)

summary.rename(columns={
    "section": "sub_item",
    "correct":"score",
}, inplace=True)

summary["questionnaire"] = "mbema"

# Step 4: Write to current directory
summary.to_csv("/Users/pdealcan/Documents/data/processed/final_features/mbema.csv", index=False)

print("✅ File 'summary_by_user_study.csv' written successfully.")
