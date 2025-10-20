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
df.sort_values(by=['userID', 'questionnaire', 'sub_item'])[['userID', 'questionnaire', 'sub_item', 'score']].to_csv("./test.csv")


# Step 1: Min-max normalize per questionnaire and sub_item
df['score'] = df.groupby(['questionnaire', 'sub_item'])['score'].transform(
    lambda x: (x - x.min()) / (x.max() - x.min())
)

df['userID'] = df['userID'].astype(str) + '_' + df['studyID'].astype(str)

# Step 4: Loop through questionnaires and plot heatmaps
for q in df['questionnaire'].unique():
    df_wide = df[df["questionnaire"] == q].pivot(index='userID', columns='sub_item', values='score')

    output_folder = "correlation_heatmaps"
    os.makedirs(output_folder, exist_ok=True)

    corr_matrix = df_wide.corr()
        
    plt.figure(figsize=(15, 15))
    sns.heatmap(corr_matrix, annot=True, cmap='coolwarm', vmin=-1, vmax=1)
    plt.title(f'Correlation Heatmap - {q}')
        
    # Save figure
    plt.savefig(os.path.join(output_folder, f'{q}_correlation_heatmap.png'))
    plt.close()  # Close figure to avoid overlap
