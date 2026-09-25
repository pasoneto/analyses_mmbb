import os
import subprocess
from tqdm import tqdm

# Chain: stage2/tapping.csv -> slice.py -> tap_sliced/*.csv -> run.m ->
# stage2/tap_metrics.csv -> calculate_scores.py -> final_features/tap.csv
# Mirrors the movement chain. run.m used to write straight to
# final_features/tap.csv, which calculate_scores.py then overwrote from a stale
# tap_metrics.csv, so the MATLAB output was discarded on every run.

#Slice trials into segments
subprocess.run(["python3", "slice.py"], cwd="./feature_extraction/tap", check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

#Feature extraction. Ported from run.m + utils/TapClass.m to Python
#(../python_port), so the pipeline no longer needs a MATLAB licence. Verified
#against the MATLAB's own output: itic/ordc/angc/bpmc/confidencec/metric_levelc
#100% identical, varc 99.9% (float noise), driftc 99.8% (rank-deficient fits on
#segments with <=4 taps). See python_port/README.md.
subprocess.run(["python3", "../python_port/run_tap.py"], cwd="./feature_extraction/tap", check=True)

#calculating final scores and writting files
subprocess.run(["python3", "calculate_scores.py"], cwd="./feature_extraction/tap", check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

#Trial-level scores (no per-participant aggregation)
subprocess.run(["python3", "trial_scores.py"], cwd="./feature_extraction/tap", check=True)
