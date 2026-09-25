"""Singing feature extraction.

Chain: stage2/singing_audio/ -> run.m -> stage2/singing_metrics.csv ->
calculate_scores.py -> final_features/singing.csv (+ singing_trial.csv).

Mirrors tap/features.py and movement/features.py. Unlike those two, this one
still calls MATLAB: the scoring in utils/melodymatching_singalong.m is built on
Audio Toolbox `pitch(Method='PEF')` and `acousticLoudness` (ISO 532-1), neither
of which has a faithful Python equivalent, so a port of this battery cannot be
verified the way movement and tap were. See README.md for what a port would take.

Scoring is slow — roughly 25-30 s per session, so ~3 h for the current 390
sessions. run.m appends as it goes and skips sessions already present in
singing_metrics.csv, so an interrupted run resumes rather than restarting.
Set SINGING_SKIP_MATLAB=1 to re-aggregate existing metrics without rescoring.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MATLAB = os.environ.get("MATLAB_BIN", "/Applications/MATLAB_R2024a.app/bin/matlab")
STAGE2 = os.environ.get("STAGE2_DIR", "/Users/pdealcan/Documents/data/processed/stage2/")

AUDIO_DIR = os.path.join(STAGE2, "singing_audio")
METRICS_CSV = os.path.join(STAGE2, "singing_metrics.csv")

if os.environ.get("SINGING_SKIP_MATLAB") == "1":
    print("SINGING_SKIP_MATLAB=1 — reusing existing singing_metrics.csv")
elif not os.path.isdir(AUDIO_DIR):
    print(f"{AUDIO_DIR} not found — run processBatteries/singing.py first. Skipping.")
    sys.exit(0)
elif not os.path.exists(MATLAB):
    # Don't fail the whole stage: feature_extraction_stage.py runs every battery
    # with check=True, and singing is the only one that still needs a licence.
    print(f"MATLAB not found at {MATLAB} — skipping singing scoring. "
          f"Set MATLAB_BIN, or SINGING_SKIP_MATLAB=1 to aggregate existing metrics.")
    sys.exit(0)
else:
    # SINGING_FIX_STIMULUS_BUGS=1 corrects the two stimulus-timing defects
    # documented in README.md. Default off, to stay comparable with results
    # produced by the original script.
    fix = "true" if os.environ.get("SINGING_FIX_STIMULUS_BUGS") == "1" else "false"
    cmd = f"run('{AUDIO_DIR}','{METRICS_CSV}',{fix})"
    proc = subprocess.run([MATLAB, "-batch", cmd], cwd=HERE)
    if proc.returncode != 0:
        # This MATLAB uses a *network* licence, so scoring also fails when the
        # licence server is unreachable (Error -15) -- a network problem, not a
        # data one. run.m appends and resumes, so re-running later picks up
        # wherever it stopped. Don't take the rest of the feature stage down
        # with it: fall through and aggregate whatever metrics already exist.
        print(f"\nMATLAB exited {proc.returncode} -- scoring incomplete. "
              f"Re-run once MATLAB is reachable; run.m resumes from {METRICS_CSV}.")
        if not os.path.exists(METRICS_CSV):
            sys.exit(0)

subprocess.run([sys.executable, "calculate_scores.py"], cwd=HERE, check=True)
