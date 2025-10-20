import pandas as pd
import json

# Required columns
required_columns = ['userID', 'studyID', 'sub_item', 'score', 'questionnaire']

# Read JSON with file paths
with open("./file_locations.json", "r") as f:
    file_locations = json.load(f)

# Check each CSV file
for name, path in file_locations.items():
    try:
        df = pd.read_csv(path)
        missing = [col for col in required_columns if col not in df.columns]
        
        if missing:
            print(f"❌ File '{name}' is missing columns: {missing}")
        else:
            print(f"✅ File '{name}' contains all required columns.")

    except Exception as e:
        print(f"❌ Could not read '{name}' ({path}): {e}")


for name, path in file_locations.items():
    df = pd.read_csv(path)
    print(df["questionnaire"].unique())
    print(df["sub_item"].unique())
         
        
