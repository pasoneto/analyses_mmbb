import pandas as pd
import numpy as np
import json

f = "/Users/pdealcan/Documents/data/processed/stage2/shared.csv"

# Load data
df = pd.read_csv(f)

# Step 1: Sort by startDateJATOS so we can keep the first occurrence of duplicates
df = df.sort_values(by=["studyID", "userID", "startDateJATOS"])

cols_demo = ["userID", "studyID", "startDateJATOS", "Education", "Gender", "What is your primary spoken language?", "What is your secondary spoken language? (If applicable)", "Where are you from?", "yearOfBirth"]
demographics = df[cols_demo]

####### Stomp
stomp = df[df["questionnaire"] == "stomp"]
stomp["answer"] = stomp["answer"].astype(float).astype(int)
stomp = (
    stomp.groupby(["userID", "studyID", "startDateJATOS", "stomp_cats"], as_index=False)
      .agg({
          "answer": "mean",
      })
)

stomp["questionnaire"] = "stomp"
stomp = stomp.rename(columns={'stomp_cats': 'sub_item',
                              'answer': 'score'})
######## BMRQ
#https://mindhive.science/tasks/barcelona-music-reward-questionnaire-bmrq?name=barcelona-music-reward-questionnaire-bmrq
bmrq = df[df["questionnaire"] == "bmrq"]
bmrq["answer"] = bmrq["answer"].astype(float).astype(int)
with open("/Users/pdealcan/Documents/code/mmbb/processing/processBattery/info_shared/scoring_bmrq.json", "r", encoding="utf-8") as f:
    scoring_bmrq = json.load(f)
reverse_map = {v: k for k, v in scoring_bmrq["question_number"].items()}
bmrq["question_number"] = bmrq["question"].map(reverse_map)

assert len(bmrq[bmrq["question_number"].isna()][["question", "question_number"]]) == 0

# Ensure question_number is integer
bmrq["question_number"] = bmrq["question_number"].astype(int)

#Invert scale for questions 2 and 5
questions_to_invert = scoring_bmrq["questions_reversed"]
bmrq.loc[bmrq["question_number"].isin(questions_to_invert), "answer"] = \
    6 - bmrq.loc[bmrq["question_number"].isin(questions_to_invert), "answer"]

# --- Compute subscore sums within groups ---
group_cols = ["studyID", "userID", "startDateJATOS"]
grouped = bmrq.groupby(group_cols)
results = []

for name, group in grouped:
    result = dict(zip(group_cols, name))  # group identifiers
    
    # Compute each subscore
    for subscore, questions in scoring_bmrq["scoring_system"].items():
        sub_df = group[group["question_number"].isin(questions)]
        result[subscore] = sub_df["answer"].sum()
    
    results.append(result)

# Convert list of dicts → DataFrame
bmrq = pd.DataFrame(results)
bmrq = bmrq[["studyID", "userID", "startDateJATOS", "BMRQ_MS_subscore", "BMRQ_EE_subscore", "BMRQ_MR_subscore", "BMRQ_SM_subscore", "BMRQ_SR_subscore", "BMRQ_totalScore"]]
bmrq = bmrq.melt(id_vars=['studyID', 'userID', 'startDateJATOS'], value_name='response')
bmrq["questionnaire"] = "bmrq"

bmrq = bmrq.rename(columns={'variable': 'sub_item',
                            'response': 'score'})

###### GOLD-MSI
gold = df[df['questionnaire'].str.contains('gold_msi', case=False, na=False)]
gold[['questionnaire', 'sub_items']] = gold['questionnaire'].str.split('gold_msi_', expand=True)

#How to
#Dimension totals
#are calculated by adding the scoresreversed as appropriatefrom questions belonging to the given
#dimension; this can also be determined from the provided spreadsheet. Dividing a dimension total by 7
#times the number of questions loading on that dimension gives the proportional score; multiplying this
#by 100 gives the percentage score.

### B-MMR
bmmr = df[df["questionnaire"] == "b_mmr"]
bmmr["answer"] = bmmr["answer"].astype(float).astype(int)
bmmr = bmmr[["studyID", "userID", "startDateJATOS", "question", "answer"]]
sub_bmmr = pd.read_csv("/Users/pdealcan/Documents/code/mmbb/processing/processBattery/info_shared/b_mmr_factors.csv")
bmmr = bmmr.rename(columns={'answer': 'score'})
bmmr = pd.merge(bmmr, sub_bmmr, on=["question"], how="left")
bmmr = (
    bmmr.groupby(["userID", "studyID", "startDateJATOS", "sub_item"], as_index=False)
      .agg({
          "score": "mean",
      })
)
bmmr["questionnaire"] = "b_mmr"
bmmr.to_csv("./test.csv")

###### Merging all scores
processed_questionnaires = [bmrq, stomp, bmmr]
df = pd.concat(processed_questionnaires)
df = pd.merge(df, demographics, on=["userID", "studyID", "startDateJATOS"], how="left")
df.to_csv("/Users/pdealcan/Documents/data/processed/final_features/shared.csv")
