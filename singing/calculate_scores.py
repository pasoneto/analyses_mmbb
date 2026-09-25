"""stage2/singing_metrics.csv -> final_features/singing.csv

run.m emits one row per (session, trial, metric). The rest of the pipeline
consumes per-participant long tables shaped like
``userID, studyID, startDateJATOS, score, sub_item, questionnaire``
(see final_features/tap.csv, mbema.csv, movement.csv), so this collapses trials
into task blocks and joins the identifiers back on.

Aggregation is the median across trials within a block. Median rather than mean
because the per-trial error distributions have a long right tail — a participant
who mumbles one tone out of sixteen should not have that trial dominate their
score, and a handful of trials still return errors of 20+ semitones where pitch
tracking locked onto an octave error or onto breath noise.

A trial-level file is written alongside it (``singing_trial.csv``), matching what
tap and movement do, so trial-level analyses don't have to re-run MATLAB.
"""
import os
import re
import sys

import numpy as np
import pandas as pd

# Test accounts and institutional accounts are dropped by the shared pipeline
# rule so singing cannot drift from the other batteries. first_stage.py applies
# it to every battery; singing bypasses first_stage's trial parsing, so it
# applies it here too.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import exclusions  # noqa: E402


STAGE2 = os.environ.get("STAGE2_DIR", "/Users/pdealcan/Documents/data/processed/stage2/")
STAGE1 = os.environ.get("STAGE1_DIR", "/Users/pdealcan/Documents/data/processed/stage1/")
FINAL = os.environ.get("FINAL_FEATURES_DIR", "/Users/pdealcan/Documents/data/processed/final_features/")

METRICS_CSV = os.path.join(STAGE2, "singing_metrics.csv")
BEHAV_CSV = os.path.join(STAGE2, "singing.csv")

# Which task block each scored trial belongs to. The MATLAB scores the two
# passes of the tone tasks separately (tone/tonerep, toneseq/toneseqrep); they
# are the same stimuli heard twice, so they aggregate into one block, and the
# pass is kept as its own column for anyone who wants the test-retest contrast.
BLOCK_RE = [
    (re.compile(r"^tone(\d+)$"), "singletone", 1),
    (re.compile(r"^tonerep(\d+)$"), "singletone", 2),
    (re.compile(r"^toneseq(\d+)$"), "toneseq", 1),
    (re.compile(r"^toneseqrep(\d+)$"), "toneseq", 2),
    (re.compile(r"^famsong_memory$"), "famsong_memory", 1),
    (re.compile(r"^famsong_along$"), "famsong_along", 1),
    (re.compile(r"^novsong_rep(\d+)$"), "novsong", 1),
]


# run.m returns numbers even for near-empty takes: a 0.13 s clip scores a
# 9.96 st pitch error. Nobody sings a tone in under a second, so those are
# aborted or failed recordings, not performances. Keep in step with
# MIN_REC_S in feedback/make_rating_task.py.
MIN_REC_S = 1.0
EXCLUDED_TRIALS_CSV = os.path.join(FINAL, "singing_excluded_trials.csv")


def drop_unusable_takes(m):
    """Drop takes that aren't performances, and write down which and why.

    1. Recordings under MIN_REC_S seconds (duration from stage2/singing.csv).
    2. Takes superseded by a retry. A study result can hold several sessions
       (component results) when a participant restarted the battery: one
       lukilapsi participant sang the eight single tones, restarted, and sang
       everything again. Aggregating by study_result pooled both takes. When a
       trial appears in more than one session of the same study result, only
       the later session's take is kept (last take wins, as singing.py does
       within a session). Trials only one session has are all kept. This
       runs after (1), so an empty retry cannot displace a real take.

    singing_metrics.csv is left untouched, so this is reversible without rescoring.
    """
    m = m.copy()
    m["trial_id"] = m["trial"].str.replace(r"_rep\d$", "", regex=True)   # novsong_repN -> novsong
    dur = pd.read_csv(BEHAV_CSV, usecols=["subject_dir", "trial_id", "duration_s"])
    dur["session"] = dur["subject_dir"].map(os.path.basename)
    m = m.merge(dur[["session", "trial_id", "duration_s"]], on=["session", "trial_id"], how="left")

    short = m["duration_s"] < MIN_REC_S
    dropped = [m[short].assign(reason=f"recording_under_{MIN_REC_S:g}s")]
    m = m[~short]

    m["comp_result"] = m["result"].str.split("_").str[1].astype(int)
    latest = m.groupby(["study_result", "trial"])["comp_result"].transform("max")
    old = m["comp_result"] < latest
    dropped.append(m[old].assign(reason="superseded_by_later_session"))
    m = m[~old]

    dropped = pd.concat(dropped)
    trials = (dropped.drop_duplicates(["session", "trial"])
                     [["userID", "studyID", "study_result", "session", "trial", "block",
                       "duration_s", "reason"]])
    trials.to_csv(EXCLUDED_TRIALS_CSV, index=False)
    for reason, g in trials.groupby("reason"):
        print(f"  dropped {len(g)} trials ({g.session.nunique()} sessions): {reason}")
    print(f"  -> {os.path.basename(EXCLUDED_TRIALS_CSV)}")
    return m.drop(columns=["trial_id", "duration_s", "comp_result"])


def classify(trial):
    for rx, block, rep in BLOCK_RE:
        if rx.match(trial):
            return block, rep
    return None, None


def main():
    if not os.path.exists(METRICS_CSV):
        raise SystemExit(f"{METRICS_CSV} not found — run.m has not produced metrics yet")

    m = pd.read_csv(METRICS_CSV)
    m = m.dropna(subset=["value"])
    m = m[np.isfinite(m["value"])]
    blocks = m["trial"].map(classify)
    m["block"] = [b for b, _ in blocks]
    m["pass"] = [p for _, p in blocks]
    m = m.dropna(subset=["block"])

    # session dir name is "<userID>__<studyID>__<studyresult>_<compresult>";
    # userIDs contain no "__" (they are uuids, numeric ids, or m12_NNN).
    parts = m["session"].str.rsplit("__", n=2, expand=True)
    m["userID"], m["studyID"], m["result"] = parts[0], parts[1], parts[2]
    m["study_result"] = m["result"].str.split("_").str[0]
    # 35 sessions carry no studyID at all; singing.py wrote str(None) into the
    # directory name, so it comes back as the literal "None" rather than a
    # missing value and would otherwise read as a real study.
    m["studyID"] = m["studyID"].replace({"None": pd.NA, "nan": pd.NA, "": pd.NA})

    m = exclusions.apply_to_frame(m, "singing")
    # after the exclusions, so the audit file lists only real participants
    m = drop_unusable_takes(m)

    m.to_csv(os.path.join(FINAL, "singing_trial.csv"), index=False)
    print(f"wrote singing_trial.csv ({len(m)} rows)")

    agg = (m.groupby(["userID", "studyID", "study_result", "block", "metric"])["value"]
             .median().reset_index())
    agg["sub_item"] = agg["block"] + "_" + agg["metric"]
    agg["questionnaire"] = "singing"
    agg = agg.rename(columns={"value": "score"})

    # startDateJATOS lives in the stage1 metadata, keyed by JATOS study result id.
    start = None
    stage1 = os.path.join(STAGE1, "singing.csv")
    if os.path.exists(stage1):
        s1 = pd.read_csv(stage1, usecols=lambda c: c in ("id", "startDateJATOS"))
        if {"id", "startDateJATOS"} <= set(s1.columns):
            s1["study_result"] = s1["id"].astype("Int64").astype(str)
            start = s1[["study_result", "startDateJATOS"]].drop_duplicates("study_result")
    if start is not None:
        agg = agg.merge(start, on="study_result", how="left")
    else:
        agg["startDateJATOS"] = pd.NA
        print("  stage1/singing.csv unavailable — startDateJATOS left empty")

    out = agg[["userID", "studyID", "startDateJATOS", "score", "sub_item", "questionnaire"]]
    os.makedirs(FINAL, exist_ok=True)
    out.to_csv(os.path.join(FINAL, "singing.csv"), index=False)
    print(f"wrote singing.csv ({len(out)} rows, {out.userID.nunique()} participants, "
          f"{out.sub_item.nunique()} sub_items)")


if __name__ == "__main__":
    main()
