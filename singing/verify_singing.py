"""Regression checks for the singing port.

    python3 verify_singing.py            # fast checks only
    python3 verify_singing.py --matlab   # also re-run the MATLAB equivalence check

The fast checks cover the extraction side: that the raw JATOS trial JSON still
parses, that stimulus metadata still resolves to a (lang, gender, range) the
annotations can be indexed by, and that every model name process_subjectdir can
construct is findable in modelF0.mat -- the failure that used to lose whole
sessions for English/High participants.

--matlab additionally scores modeldir_fi_female_mid with both the vendored code
and the colleague's untouched original and asserts they agree bit-for-bit. Run
it after touching anything in utils/.
"""
import glob
import os
import re
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd
import scipy.io as sio

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "processBatteries"))
import singing as extract  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
UTILS = os.path.join(HERE, "utils")
ORIGINAL = "/Users/pdealcan/Documents/code/mmbb/processing/mmbb-mb-singing/analysis_scripts_for_subjdir"
MATLAB = os.environ.get("MATLAB_BIN", "/Applications/MATLAB_R2024a.app/bin/matlab")
PIPELINE = os.path.join(HERE, "..", "..")
STAGE2_SINGING = os.path.join(
    os.environ.get("STAGE2_DIR", "/Users/pdealcan/Documents/data/processed/stage2/"),
    "singing.csv")
FINAL_SINGING = os.path.join(
    os.environ.get("FINAL_FEATURES_DIR",
                   "/Users/pdealcan/Documents/data/processed/final_features/"),
    "singing.csv")

failures = []


def check(name, ok, detail=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  [{detail}]" if detail else ""))
    if not ok:
        failures.append(name)


def check_extraction():
    print("\nextraction")
    paths = sorted(glob.glob(os.path.join(extract.RAW_DIR, "study_result_*", "comp-result_*", "data.txt")))
    check("raw singing export present", len(paths) > 0, f"{len(paths)} component results")
    if not paths:
        return

    parsed = with_audio = with_meta = 0
    for p in paths:
        trials = extract.read_trials(p)
        if not trials:
            continue
        parsed += 1
        if any(t.get("trial_type") == "html-audio-response" and t.get("id") in extract.ALL_IDS
               and isinstance(t.get("response"), str) for t in trials):
            with_audio += 1
            if all(extract.session_metadata(trials).values()):
                with_meta += 1

    check("trial JSON parses", parsed > 0.95 * len(paths), f"{parsed}/{len(paths)}")
    check("sessions with recordings", with_audio >= 380, f"{with_audio}")
    # Every session that has audio must also resolve its stimulus metadata,
    # otherwise it silently drops out of scoring.
    check("all recorded sessions resolve lang/gender/range",
          with_meta == with_audio, f"{with_meta}/{with_audio}")


def check_model_names():
    print("\nmodel lookup")
    model = sio.loadmat(os.path.join(UTILS, "getModelF0", "modelF0.mat"),
                        squeeze_me=True, struct_as_record=False)["model"]
    names = {str(x.name) for x in model}

    genders, ranges = ["Male", "Female"], ["Low", "Mid", "High"]
    wanted = []
    for g in genders:
        for r in ranges:
            for song in ["HappyBirthday", "PaljonOnneaVaan", "TimeItIs", "KelloLaulu"]:
                wanted.append(f"{song}/{g}/{r}")
            wanted += [f"SingleTones/{g}/{r}_{i}" for i in range(1, 9)]
            wanted += [f"ToneSequences/{g}/{r}_{i}" for i in range(1, 11)]

    def resolvable(n):
        if n in names:
            return True
        alt = n[:-5] + "/Hi" if n.endswith("/High") else None
        return bool(alt and alt in names)

    missing = [n for n in wanted if not resolvable(n)]
    check("every constructible model name resolves", not missing,
          f"{len(wanted)} names" if not missing else f"missing {missing[:4]}")
    # The specific case that used to throw.
    check("TimeItIs High falls back to Hi",
          "TimeItIs/Male/High" not in names and "TimeItIs/Male/Hi" in names,
          "fallback exercised")


def score(script_dir, subject, out_mat, extra_arg=""):
    cmd = f"r = process_subjectdir('{subject}'{extra_arg}); save('{out_mat}','r');"
    r = subprocess.run([MATLAB, "-batch", cmd], cwd=script_dir, capture_output=True)
    if not os.path.exists(out_mat):
        raise RuntimeError(f"MATLAB produced nothing:\n{r.stdout.decode()[-1500:]}")


def flatten(o):
    fields = ["pitcherror", "rhythmerror", "rhythmerror_singalong",
              "rhythmerror_delay", "pitcherror_per_note"]
    out = {}

    def grab(x, label):
        if x is None or not hasattr(x, "_fieldnames"):
            return
        for f in fields:
            if not hasattr(x, f):
                continue
            for i, v in enumerate(np.atleast_1d(np.asarray(getattr(x, f), dtype=float))):
                out[f"{label}.{f}[{i}]"] = v

    grab(o.famsong_along_data, "famsong_along")
    grab(o.famsong_memory_data, "famsong_memory")
    for i in range(3):
        grab(o.novsong_data[i], f"novsong{i}")
    for i in range(10):
        grab(o.toneseq_data[i], f"toneseq{i}")
        grab(o.toneseqrep_data[i], f"toneseqrep{i}")
    for i in range(8):
        grab(o.tone_data[i], f"tone{i}")
        grab(o.tonerep_data[i], f"tonerep{i}")
    return out


def check_matlab_equivalence():
    print("\nMATLAB equivalence (vendored vs the colleague's original)")
    subject = os.path.join(ORIGINAL, "modeldir_fi_female_mid")
    if not os.path.isdir(subject) or not os.path.exists(MATLAB):
        check("reference inputs available", False, "modeldir or MATLAB missing")
        return
    with tempfile.TemporaryDirectory() as tmp:
        a, b = os.path.join(tmp, "orig.mat"), os.path.join(tmp, "mine.mat")
        score(ORIGINAL, subject, a)
        score(UTILS, subject, b)
        O = flatten(sio.loadmat(a, squeeze_me=True, struct_as_record=False)["r"])
        M = flatten(sio.loadmat(b, squeeze_me=True, struct_as_record=False)["r"])

    keys = sorted(set(O) & set(M))
    check("same set of scored values", set(O) == set(M),
          f"{len(keys)} shared, {len(set(O) ^ set(M))} unmatched")
    same = sum(1 for k in keys
               if (np.isnan(O[k]) and np.isnan(M[k]))
               or np.isclose(O[k], M[k], rtol=1e-12, atol=1e-15))
    check("all values bit-identical", same == len(keys), f"{same}/{len(keys)}")


def check_id_remap():
    """The ID106 corrections must survive, and must stay unambiguous."""
    print("\nparticipant-ID remap")
    sys.path.insert(0, os.path.join(PIPELINE))
    try:
        import id_remap
    except ImportError:
        check("id_remap importable", False, "module missing")
        return
    remap = id_remap.load()
    check("id_remap.csv present", bool(remap), f"{len(remap)} corrections")
    if not remap:
        return

    df = pd.read_csv(id_remap.REMAP_CSV, dtype=str)
    check("one canonical id per study result",
          df.groupby("study_result").canonical_userID.nunique().max() == 1,
          "no study result maps to two participants")

    # The grouping this rests on: each visit is one mbema + one emotion_old +
    # one singing + twelve rhythm. If a future export changes that, the mapping
    # was derived under assumptions that no longer hold.
    per = df.groupby("canonical_userID").battery.value_counts().unstack(fill_value=0)
    expected = {"mbema": 1, "emotion_old": 1, "singing": 1, "rhythm": 12}
    ok = all((per[b] == n).all() for b, n in expected.items() if b in per.columns)
    check("each visit has the expected battery mix", ok,
          f"{len(per)} participants x {dict(expected)}")

    # And it must actually have been applied to the extracted singing sessions.
    if os.path.exists(STAGE2_SINGING):
        beh = pd.read_csv(STAGE2_SINGING, usecols=["userID", "study_result"], dtype=str)
        sing = {k for k, v in remap.items()}
        hit = beh[beh.study_result.isin(sing)]
        bad = sorted(hit[hit.userID == "ID106"].study_result.unique())
        check("no extracted session still labelled ID106", not bad, bad or "clean")

def check_exclusions():
    """Test and institutional accounts must not reach final_features."""
    print("\nparticipant exclusions")
    sys.path.insert(0, PIPELINE)
    try:
        import exclusions
    except ImportError:
        check("exclusions importable", False, "module missing")
        return
    listed = exclusions.load_excluded_ids()
    check("excluded_participants.csv present", bool(listed), f"{len(listed)} institutional")

    # The pattern must still catch every test account the data has ever held.
    known = [
        "test", "test_1", "test_01", "test_12345", "testPilot01", "participantTEST",
        "test_netta", "testi_oona", "jenny_pilotti", "paavo_pilot", "paulapilot2",
        "testi_tabl_ja_sennheiser_hiljaa", "test_1212_yoga_tbone_gain90",
    ]
    missed = [k for k in known if not exclusions.TEST_ID_RE.search(k)]
    check("pattern catches known test accounts", not missed, missed or f"{len(known)} checked")

    # ...and must catch nothing that looks like a real participant.
    real = ["013a8728-b243-4015-b104-90ee8b321a55", "ID108", "BUS023", "3003", "519"]
    caught = [r for r in real if exclusions.TEST_ID_RE.search(r)]
    check("pattern spares real ids", not caught, caught or f"{len(real)} checked")

    ff = os.environ.get("FINAL_FEATURES_DIR",
                        "/Users/pdealcan/Documents/data/processed/final_features/")
    leaked = {}
    for path in sorted(glob.glob(os.path.join(ff, "*.csv"))):
        try:
            ids = pd.read_csv(path, usecols=["userID"], dtype=str,
                              low_memory=False)["userID"].dropna().unique()
        except Exception:
            continue
        hit = [i for i in ids if exclusions.TEST_ID_RE.search(i) or i in listed]
        if hit:
            leaked[os.path.basename(path)] = hit
    check("no excluded participant in final_features", not leaked,
          "clean across all batteries" if not leaked else leaked)


def check_unusable_takes():
    """Near-empty takes and superseded retries must not reach the scores (calculate_scores.py)."""
    print("\nunusable takes")
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import calculate_scores as cs
    ff = os.environ.get("FINAL_FEATURES_DIR",
                        "/Users/pdealcan/Documents/data/processed/final_features/")
    trial_csv = os.path.join(ff, "singing_trial.csv")
    if not os.path.exists(trial_csv):
        check("singing_trial.csv present", False, "run calculate_scores.py")
        return
    t = pd.read_csv(trial_csv, usecols=["session", "trial", "study_result", "result"], dtype=str)
    t = t.drop_duplicates(["session", "trial"])
    t["trial_id"] = t["trial"].str.replace(r"_rep\d$", "", regex=True)
    d = pd.read_csv(cs.BEHAV_CSV, usecols=["subject_dir", "trial_id", "duration_s"])
    d["session"] = d["subject_dir"].map(os.path.basename)
    j = t.merge(d[["session", "trial_id", "duration_s"]], on=["session", "trial_id"], how="left")
    short = j[j["duration_s"] < cs.MIN_REC_S]
    check(f"no scored take under {cs.MIN_REC_S:g} s", short.empty,
          f"{len(short)} found, e.g. {short.session.iloc[0]}/{short.trial.iloc[0]}" if len(short) else
          f"{len(j)} scored takes checked")
    dup = t.groupby(["study_result", "trial"]).session.nunique()
    dup = dup[dup > 1]
    check("one take per trial per study result", dup.empty,
          f"{len(dup)} duplicated, e.g. {dup.index[0]}" if len(dup) else "no pooled retries")
    check("singing_excluded_trials.csv present", os.path.exists(cs.EXCLUDED_TRIALS_CSV),
          os.path.basename(cs.EXCLUDED_TRIALS_CSV))


if __name__ == "__main__":
    check_extraction()
    check_model_names()
    check_id_remap()
    check_exclusions()
    check_unusable_takes()
    if "--matlab" in sys.argv:
        check_matlab_equivalence()
    else:
        print("\n(skipping MATLAB equivalence check; pass --matlab to run it)")

    print()
    if failures:
        print(f"FAILED: {', '.join(failures)}")
        sys.exit(1)
    print("all checks passed")
