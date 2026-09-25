import subprocess

CWD = "./feature_extraction/movement"

# Every step is check=True: a silent failure here leaves the NEXT stage reading
# whatever happens to be on disk from a previous run, which is how stale slices
# and stale temp tables have corrupted this pipeline before.
def step(desc, cmd):
    print(f"[movement] {desc}")
    subprocess.run(cmd, cwd=CWD, check=True)

# Slice trials into segments. slice.py clears its output directory first.
step("slicing trials", ["python3", "slice.py"])

# Feature extraction. Ported from run.m + utils/*.m to Python (../python_port),
# so the pipeline no longer needs a MATLAB licence. Verified against the MATLAB's
# own output: every feature 100% identical except phaseConsistency, where 3 of
# 12786 values come from a segment whose bandpass output is numerically zero.
# See python_port/README.md.
step("features", ["python3", "../python_port/run_movement.py"])

# Merging the per-trial tables into stage2/movement_features.csv
step("merging features", ["python3", "merge_features.py"])

# Per-trial quality control. MUST run after slicing and BEFORE calculate_scores.py,
# which reads the flag it writes to exclude trials with a dead accelerometer.
step("trial QC", ["python3", "trial_qc.py"])

# Calculating final per-participant scores and writing files
step("participant scores", ["python3", "calculate_scores.py"])

# Trial-level scores (no per-participant aggregation). Reads the QC flag too.
step("trial-level scores", ["python3", "trial_scores.py"])
