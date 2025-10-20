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

# Read CSV and select only required columns
dfs = []
for name, path in file_locations.items():
    df = pd.read_csv(path)[colsInterest]
    dfs.append(df)

# Combine all DataFrames into one
df = pd.concat(dfs, ignore_index=True)

#Remove participant duplicated tests
df = df.drop_duplicates(subset=['studyID', 'userID', 'questionnaire', 'sub_item'])

to_change = ['bmrq', 'b_mmr', 'stomp']
df.loc[df['questionnaire'].isin(to_change), 'questionnaire'] = 'shared'

# Get the unique questionnaires per studyID and userID
unique_names = df.groupby(['studyID', 'userID'])['questionnaire'].agg(lambda x: list(set(x))).reset_index()

df['userID'] = df['userID'].astype(str) + '_' + df['studyID'].astype(str)

print(len(df["userID"].unique()))


unique_counts = df.groupby(['studyID', 'userID'])['questionnaire'].nunique().reset_index()
unique_counts = unique_counts.rename(columns={'questionnaire': 'num_unique_questionnaires'})

unique_counts.to_csv("./test.csv")

import matplotlib.pyplot as plt

counts = unique_counts['num_unique_questionnaires'].value_counts().sort_index()

plt.figure(figsize=(8,5))
bars = plt.bar(counts.index, counts.values, edgecolor='black')

# Add numbers on top of each bar
for bar in bars:
    height = bar.get_height()
    plt.text(bar.get_x() + bar.get_width()/2, height + 0.1, str(int(height)), ha='center', va='bottom')

plt.xlabel('Number of Unique Questionnaires')
plt.ylabel('Number of Users')
plt.title('Histogram of Unique Questionnaires per User')
plt.xticks(counts.index)
plt.show()


unique_names[unique_names["studyID"] == "m12"].to_csv("./m12.csv")

