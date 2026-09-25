import numpy as np
import pandas as pd
import glob

# Path to saved CSVs
folder = "/Users/pdealcan/Documents/code/mmbb/analyses/movement/utils/temp/"
files = glob.glob(f"{folder}/*.csv")

# Read and concatenate all tables
dfs = [pd.read_csv(f) for f in files]
df = pd.concat(dfs, ignore_index=True)

print(df.columns)

id_vars = ['userID', 'studyID', 'stimulus', 'startDateJATOS']

# Define feature groups
simple_features = ['rms', 'strength', 'periodVal', 'ed', 'bpms', 'originalbpm']
matrix_features = ['phaseConsistency', 'proportion']

# ----- Melt simple features -----
df_simple = pd.melt(df, id_vars=id_vars,
                    value_vars=[col for col in df.columns if any(col.startswith(f) for f in simple_features)],
                    var_name='feature', value_name='value')

# Extract numeric index for simple features
df_simple['bpm_segment'] = df_simple['feature'].str.extract('_(\d+)$').astype(float)
df_simple['feature'] = df_simple['feature'].str.replace(r'_\d+$', '', regex=True)
df_simple['metric_level'] = None  # no second index for simple features

# ----- Melt matrix features -----
df_matrix = pd.melt(df, id_vars=id_vars,
                    value_vars=[col for col in df.columns if any(col.startswith(f) for f in matrix_features)],
                    var_name='feature', value_name='value')

# Extract both numeric indices for matrix features
indices = df_matrix['feature'].str.extract(r'_(\d+)_(\d+)$').astype(float)
df_matrix['bpm_segment'] = indices[0]
df_matrix['metric_level'] = indices[1]
df_matrix['feature'] = df_matrix['feature'].str.replace(r'_\d+_\d+$', '', regex=True)

# ----- Combine everything -----
df_long = pd.concat([df_simple, df_matrix], ignore_index=True)

# Optional: sort for readability
df_long = df_long.sort_values(by=id_vars + ['feature', 'bpm_segment', 'metric_level']).reset_index(drop=True)

# Tag trial type
conditions = [
    df_long['stimulus'].str.contains('silence', case=False, na=False),
    df_long['stimulus'].str.contains('metronome', case=False, na=False)
]

# Define choices corresponding to conditions
choices = ['self_paced', 'bounce']

# Default value if none of the conditions match
df_long['dance_type'] = np.select(conditions, choices, default='free_dance')

df_long = df_long.dropna(subset=['value'])

# Add original bpm values
bpm_info = df_long[df_long["feature"] == "originalbpm"]
bpm_info.rename(columns={ "value": "originalbpm" }, inplace=True)

df_long = df_long[df_long["feature"] != "originalbpm"]
bpm_info = bpm_info[["userID", "studyID", "stimulus", "startDateJATOS", "bpm_segment", "originalbpm"]]
df_long = pd.merge(df_long, bpm_info, on=["userID", "studyID", "stimulus", "startDateJATOS", "bpm_segment"], how="left")

df_long.to_csv("/Users/pdealcan/Documents/data/processed/stage2/movement_features.csv")

print("Finished merging features for movement")
