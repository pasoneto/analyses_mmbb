import pandas as pd
import numpy as np
import json

f = "/Users/pdealcan/Documents/data/processed/stage2/shared.csv"

# Load data
df = pd.read_csv(f)

# Step 1: Sort by startDateJATOS so we can keep the first occurrence of duplicates
df = df.sort_values(by=["studyID", "userID", "startDateJATOS"])

cols_demo = ["userID", "studyID", "startDateJATOS", "Education", "Gender", "What is your primary spoken language?", "What is your secondary spoken language? (If applicable)", "Where are you from?", "yearOfBirth"]
# Collapse to one row per session before merging onto scores. Each demographic
# column has at most one non-null value per (userID, studyID, startDateJATOS),
# and .first() takes that non-null value, so this avoids the merge fanning each
# score row out across the ~72 raw rows per session.
demographics = (
    df[cols_demo]
      .groupby(["userID", "studyID", "startDateJATOS"], as_index=False)
      .first()
)

# `yearOfBirth` is actually a date of birth string (e.g. "2006-06-19"). Parse it,
# drop impossible birth years, and compute age at the time of the session from the
# JATOS start timestamp (ms). startDateJATOS stays in ms because it is a merge key.
demographics["dob"] = pd.to_datetime(
    demographics["yearOfBirth"].astype(str).str.strip("[]'"), errors="coerce"
)
demographics.loc[
    (demographics["dob"].dt.year < 1900) | (demographics["dob"].dt.year > 2025), "dob"
] = pd.NaT
_session_date = pd.to_datetime(demographics["startDateJATOS"], unit="ms", errors="coerce")
demographics["age_years"] = ((_session_date - demographics["dob"]).dt.days / 365.25).round(1)
# Drop implausible ages (bad DOB entries, e.g. default future dates -> negative age).
demographics.loc[
    (demographics["age_years"] < 5) | (demographics["age_years"] > 100), "age_years"
] = np.nan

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
with open("./feature_extraction/shared/info_shared/scoring_bmrq.json", "r", encoding="utf-8") as f:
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

###### GOLD-MSI and GOLD-DSI
# Raw data stores every gold item under a `gold_msi_<subscale>` label. The
# "dancing" subscale is conceptually the Goldsmiths Dance Sophistication Index
# (Gold-DSI); "perceptual" and "singing" belong to the Gold-MSI. Split them
# into two questionnaires, reverse-score flagged items, and average per subscale.
gold = df[df["questionnaire"].str.contains("gold", case=False, na=False)].copy()
gold["sub_item"] = gold["questionnaire"].str.replace("gold_msi_", "", regex=False)
gold["questionnaire"] = np.where(gold["sub_item"] == "dancing", "gold_dsi", "gold_msi")
gold["answer"] = gold["answer"].astype(float).astype(int)

# Reverse-score flagged items. Items are on a 1-5 Likert scale, so 1<->5, 2<->4.
categories_gold = pd.read_csv("./feature_extraction/shared/info_shared/questionnaire_categories.csv")
invert_map = categories_gold[["eng", "invert"]].drop_duplicates("eng")
gold = pd.merge(gold, invert_map, left_on="question", right_on="eng", how="left")
gold["invert"] = gold["invert"].fillna(0)
gold.loc[gold["invert"] == 1, "answer"] = 6 - gold.loc[gold["invert"] == 1, "answer"]

gold = gold.rename(columns={"answer": "score"})
gold = (
    gold.groupby(["userID", "studyID", "startDateJATOS", "questionnaire", "sub_item"], as_index=False)
      .agg({
          "score": "mean",
      })
)


### B-MMR
bmmr = df[df["questionnaire"] == "b_mmr"]
bmmr["answer"] = bmmr["answer"].astype(float).astype(int)
bmmr = bmmr[["studyID", "userID", "startDateJATOS", "question", "answer"]]
sub_bmmr = pd.read_csv("./feature_extraction/shared/info_shared/b_mmr_factors.csv")
bmmr = bmmr.rename(columns={'answer': 'score'})
bmmr = pd.merge(bmmr, sub_bmmr, on=["question"], how="left")
bmmr = (
    bmmr.groupby(["userID", "studyID", "startDateJATOS", "sub_item"], as_index=False)
      .agg({
          "score": "mean",
      })
)
bmmr["questionnaire"] = "b_mmr"
#bmmr.to_csv("./test.csv")

###### Merging all scores
processed_questionnaires = [bmrq, stomp, bmmr, gold]
df = pd.concat(processed_questionnaires)
df = pd.merge(df, demographics, on=["userID", "studyID", "startDateJATOS"], how="left")

# Collapse repeat demographics sessions to one per participant. Some participants
# answered the shared battery more than once (same userID+studyID, different
# startDateJATOS); keeping every session produces duplicate (userID, sub_item)
# rows, so a per-item count exceeds the unique-userID count. Keep the latest
# session only. Longitudinal waves are different studyIDs, so they are preserved.
df = df.reset_index(drop=True)
# Missing dates -> -1 so a participant with a single undated session is kept
# (NaN == NaN is False, which would otherwise drop every undated row).
df["_sd"] = pd.to_numeric(df["startDateJATOS"], errors="coerce").fillna(-1)
df = df[df["_sd"] == df.groupby(["userID", "studyID"])["_sd"].transform("max")].drop(columns="_sd")

df.to_csv("/Users/pdealcan/Documents/data/processed/final_features/shared.csv")
