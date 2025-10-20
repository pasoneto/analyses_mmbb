import pandas as pd
import json
import seaborn as sns
import matplotlib.pyplot as plt
import os

# Required columns
colsInterest = ['userID', 'studyID', 'sub_item', 'score', 'questionnaire']

# Read JSON with file paths
with open("./file_locations.json", "r") as f:
    file_locations = json.load(f)

dfs = []
# Read CSV and select only required columns dfs = []
for name, path in file_locations.items():
    df = pd.read_csv(path)[colsInterest]
    dfs.append(df)

# Combine all DataFrames into one
df = pd.concat(dfs, ignore_index=True)

#Remove participant duplicated tests
df = df.drop_duplicates(subset=['studyID', 'userID', 'questionnaire', 'sub_item'])

# Get the unique questionnaires per studyID and userID
unique_names = df.groupby(['studyID', 'userID'])['questionnaire'].agg(lambda x: list(set(x))).reset_index()
unique_names.rename(columns={'questionnaire': 'unique_questionnaires'}, inplace=True)
unique_names[unique_names["studyID"] == "funchinese"].to_csv("./funchinese.csv")

# Step 1: Min-max normalize per questionnaire and sub_item
df['score'] = df.groupby(['questionnaire', 'sub_item'])['score'].transform(
    lambda x: (x - x.min()) / (x.max() - x.min())
)

df['userID'] = df['userID'].astype(str) + '_' + df['studyID'].astype(str)

# Step 4: Loop through questionnaires and plot heatmaps
df_wide = df.pivot(index='userID', columns=['questionnaire','sub_item'], values='score')
df_wide.columns = [f"{test}_{sub}" for test, sub in df_wide.columns]

corr = df_wide.corr()

# Plot clustered heatmap
#sns.set(style="white")
cg = sns.clustermap(
    corr,
    cmap="coolwarm",
    annot=True,
    fmt=".2f",
    linewidths=0.5,
    figsize=(45, 45),
    row_cluster=True,
    col_cluster=True
)

plt.setp(cg.ax_heatmap.yaxis.get_majorticklabels(), rotation=0)  # y-axis labels upright
plt.savefig(f'./between_correlation.png')
plt.close()  # Close figure to avoid overlap

