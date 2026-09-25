"""Expert rating task for the singing battery.

Packages singing recordings into an offline, browser-based rating task: for
each item the expert sees the instructions the participant saw, can play the
stimulus and the participant's recording, and rates the singing. Ratings stay
on the expert's computer and are downloaded as a CSV.

The task is blind. The package carries no automatic scores and no participant
IDs; each item has only an opaque code. The mapping from code to
session/trial (and the pipeline's scores for that trial, for the later
comparison) is written to a separate key file *outside* the package, so the
package can be sent to raters and the key kept back.

Two ways to choose items:
  --user / --session   one participant's whole session, in the order they did it
  --sample N           N recordings per task block across participants,
                       stratified over the pipeline's pitch_error_note so the
                       whole range of performance is covered, at most one
                       recording per participant per block
--repeats F adds a fraction F of the items again under new codes, for
intra-rater reliability. Sample mode shuffles the order per rater.

Everything a rater receives is encrypted: the item list and every audio file
are AES-256-GCM encrypted under a key derived from a passphrase (PBKDF2-SHA256,
600,000 iterations). The page decrypts in the browser, in memory. Audio goes
from ffmpeg straight into the encryptor, so no plaintext copy is written.
Send the passphrase by a different channel from the package.

Output:
  <out>/<name>/index.html   open this (works from file://, no server)
  <out>/<name>/task.js      encrypted item list, plus the KDF salt and item count
  <out>/<name>/audio/*.js   encrypted recordings and stimuli
  <out>/<name>_key.csv      item code -> session, trial, pipeline scores. NEVER SEND.

The passphrase comes from, in order: --passphrase-file, $SINGING_RATING_PASSPHRASE,
or an interactive prompt. --generate-passphrase makes a strong one and writes it
to <out>/<name>_passphrase.txt (owner-only permissions) without printing it.

Usage:
  python3 make_rating_task.py --sample 12 --name pilot --generate-passphrase
  python3 make_rating_task.py --user <userID> --name user_<userID>
"""
import argparse
import base64
import getpass
import json
import secrets
import os
import random
import re
import shutil
import subprocess
import sys
import uuid
import zipfile

import numpy as np
import pandas as pd
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

HERE = os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------ paths and battery layout

REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))           # processing/
MMBB = os.path.abspath(os.path.join(REPO, "..", "mmBB"))                     # battery implementation

STAGE2 = os.environ.get("STAGE2_DIR", "/Users/pdealcan/Documents/data/processed/stage2/")
FINAL = os.environ.get("FINAL_FEATURES_DIR", "/Users/pdealcan/Documents/data/processed/final_features/")
AUDIO_DIR = os.path.join(STAGE2, "singing_audio")
RAW_DIR = os.environ.get("SINGING_RAW_DIR", "/Users/pdealcan/Documents/data/raw/singing")
TRIAL_CSV = os.path.join(FINAL, "singing_trial.csv")

# mmBB/songs/singing is missing TimeItIs (the English novel song); the copy
# shipped with the colleague's scoring code has every stimulus.
STIM_DIR = os.environ.get(
    "SINGING_STIM_DIR",
    os.path.join(REPO, "mmbb-mb-singing", "analysis_scripts_for_subjdir", "singing"))
TRANSLATIONS_JS = os.path.join(MMBB, "utils", "translations.js")

FAMSONG = {"en": "HappyBirthday", "fi": "PaljonOnneaVaan"}
NOVSONG = {"en": "TimeItIs", "fi": "KelloLaulu"}
# Which translations.js keys the participant saw before each kind of trial, in
# the order they saw them (see mmBB/src/batteries/singing.html).
INSTRUCTIONS = {
    "tone":        ["singBack", "toneFirst"],
    "tonerep":     ["singAlongIndividual", "toneListenFirst"],
    "toneseq":     ["nextTaskSingBack", "melodyListenFirst"],
    "toneseqrep":  ["shortMelodySing", "listenFirstShortMelody"],
    "famsong_memory": ["nextTaskHappyBirthday", "lyricsAre"],
    "famsong_along":  ["nextTaskSingAlongHappyBirthday", "lyricsAreSingAlong"],
    "novsong":     ["finalTask", "theLyricsGoLike", "nextHearThreeTimes"],
}
KIND_BLOCK = {"tone": "singletone", "tonerep": "singletone", "toneseq": "toneseq",
              "toneseqrep": "toneseq", "famsong_memory": "famsong_memory",
              "famsong_along": "famsong_along", "novsong": "novsong"}
TRIAL_RE = re.compile(r"^(toneseqrep|toneseq|tonerep|tone)(\d+)$|^(famsong_memory|famsong_along|novsong)$")

# run.m returns numbers even for near-empty takes (a 0.13 s clip scores a
# 9.96 st pitch error), and 644 scored trials are under a second long. Nobody
# can sing a tone in that time, so those takes are shown as unscored and are
# left out of both the participant's block medians and the per-trial reference.
MIN_REC_S = 1.0


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, check=True).stdout

def load_translations():
    """translations.js is a browser script of `var x = {...}` blocks; let node evaluate it."""
    js = ("const fs=require('fs');const src=fs.readFileSync(process.argv[1],'utf8');"
          "const t=new Function(src+';return {singing,buttons};')();"
          "process.stdout.write(JSON.stringify(t));")
    return json.loads(sh(["node", "-e", js, TRANSLATIONS_JS]))


def clean_html(s):
    """Drop images and onclick hooks that only work inside the battery."""
    s = re.sub(r"<img[^>]*>", "", s or "")
    s = re.sub(r"\s*on\w+=\"[^\"]*\"", "", s)
    return s.strip()

def stim_path(kind, n, gender, rng, lang):
    def pick(folder, stem):
        for s in ([stem, stem.replace("High", "Hi")] if "High" in stem else [stem]):
            p = os.path.join(STIM_DIR, folder, gender, s + ".mp3")
            if os.path.exists(p):
                return p
        return None
    if kind in ("tone", "tonerep"):
        return pick("SingleTones", f"{rng}_{n}")
    if kind in ("toneseq", "toneseqrep"):
        return pick("ToneSequences", f"{rng}_{n}")
    if kind in ("famsong_memory", "famsong_along"):
        return pick(FAMSONG[lang], rng)
    if kind == "novsong":
        return pick(NOVSONG[lang], rng)


def stim_timing(kind, d):
    """When the stimulus played, and where the scored response should be,
    in seconds from the start of the recording (see singing.html on_start and
    gen_model_dirs.m, which lays out the "perfect participant" the same way)."""
    if kind in ("tone", "toneseq"):              # listen, then sing back
        return {"heard": [0.0], "target": [d + 1.0]}
    if kind in ("tonerep", "toneseqrep"):        # heard twice, sing along with the 2nd
        return {"heard": [0.0, d + 1.0], "target": [d + 1.0]}
    if kind == "famsong_along":                  # 3 s count-in
        return {"heard": [3.0], "target": [3.0]}
    if kind == "novsong":                        # 3 s count-in, three repetitions
        t = [3.0, 4.0 + d, 5.0 + 2 * d]
        return {"heard": t, "target": t}
    return {"heard": [], "target": [3.0]}        # famsong_memory: nothing heard

def trial_order(session):
    """trial_index of each recording, from the raw JATOS result.

    data.csv's timeEnd can't order trials: jsPsych.data.addProperties stamps
    the latest timeEnd onto every earlier trial too, so it is one value per
    session. The raw result keeps jsPsych's own trial_index.
    """
    result = session.rsplit("__", 1)[-1]
    sr, cr = result.split("_", 1)
    path = os.path.join(RAW_DIR, f"study_result_{sr}", f"comp-result_{cr}", "data.txt")
    if not os.path.exists(path):
        return {}
    sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "processBatteries"))
    from singing import read_trials
    order = {}
    for t in read_trials(path):
        if t.get("trial_type") == "html-audio-response" and t.get("id"):
            order[t["id"]] = t.get("trial_index", 0)   # last take wins, as in singing.py
    return order

TEMPLATE = os.path.join(HERE, "rating_template.html")
OUT_DIR = os.environ.get("SINGING_RATING_OUT", os.path.join(FINAL, "singing_expert_rating"))

# 1..7 scales. Each block gets the dimensions that make sense for it. A single
# tone has no contour, intervals or rhythm. Keys match the pipeline metric
# each scale is meant to be compared against (see the key file).
SCALES = {
    "pitch":    {"label": "Pitch accuracy", "lo": "very inaccurate", "hi": "very accurate",
                 "help": "How close the sung pitches are to the target notes. For melodies and songs, judge relative pitch: singing the whole thing in a different key is not an error."},
    "contour":  {"label": "Melodic contour", "lo": "very different", "hi": "identical",
                 "help": "Does the melody go up and down in the same places as the target?"},
    "intervals": {"label": "Interval accuracy", "lo": "very inaccurate", "hi": "very accurate",
                  "help": "Are the sizes of the jumps between notes right?"},
    "rhythm":   {"label": "Rhythm / timing", "lo": "very inaccurate", "hi": "very accurate",
                 "help": "Are note durations and timing right? For sing-along items: is the singer in time with the stimulus?"},
    "overall":  {"label": "Overall singing accuracy", "lo": "very poor", "hi": "excellent",
                 "help": "Your overall judgement of how accurately the task was performed."},
}
BLOCK_SCALES = {
    "singletone": ["pitch", "overall"],
    "toneseq": ["pitch", "contour", "intervals", "rhythm", "overall"],
    "famsong_memory": ["pitch", "contour", "intervals", "rhythm", "overall"],
    "famsong_along": ["pitch", "contour", "intervals", "rhythm", "overall"],
    "novsong": ["pitch", "contour", "intervals", "rhythm", "overall"],
}
# The pipeline metric each scale is compared against, written to the key file.
SCALE_METRIC = {"pitch": "pitch_error_note", "contour": "parsons_distance",
                "intervals": "interval_error", "rhythm": "rhythmerror"}
BLOCKS = list(BLOCK_SCALES)


def load_trials():
    """Scored trials with their recording duration, one row per (session, trial id)."""
    t = pd.read_csv(TRIAL_CSV, usecols=["session", "trial", "metric", "value", "userID", "block"])
    t["trial_id"] = t.trial.str.replace(r"_rep\d$", "", regex=True)
    d = pd.read_csv(os.path.join(STAGE2, "singing.csv"), usecols=["subject_dir", "trial_id", "duration_s"])
    d["session"] = d.subject_dir.map(os.path.basename)
    t = t.merge(d[["session", "trial_id", "duration_s"]], on=["session", "trial_id"], how="left")
    t = t[~(t.duration_s < MIN_REC_S)]
    # novsong is scored per repetition; the expert hears the whole take, so
    # compare against the mean of the three repetitions.
    wide = (t.groupby(["session", "trial_id", "userID", "block", "duration_s", "metric"], dropna=False)["value"]
              .mean().unstack("metric").reset_index())
    return wide


def pick_sample(trials, n, seed):
    rng = np.random.default_rng(seed)
    out = []
    for block in BLOCKS:
        b = trials[(trials.block == block) & trials.pitch_error_note.notna()].copy()
        if b.empty:
            continue
        # one recording per participant per block, chosen at random
        b = b.sample(frac=1, random_state=int(rng.integers(1 << 31))).drop_duplicates("userID")
        k = min(n, len(b))
        # stratify over the automatic score so raters hear the whole range
        b["stratum"] = pd.qcut(b.pitch_error_note.rank(method="first"), q=min(5, k), labels=False)
        per = np.full(b.stratum.nunique(), k // b.stratum.nunique())
        per[: k - per.sum()] += 1
        for s, m in zip(sorted(b.stratum.unique()), per):
            out.append(b[b.stratum == s].head(int(m)))
    return pd.concat(out)[["session", "trial_id"]].values.tolist()


def session_items(session, trials):
    have = set(trials.loc[trials.session == session, "trial_id"])
    order = trial_order(session)
    meta = pd.read_csv(os.path.join(AUDIO_DIR, session, "data.csv")).rename(columns={"Unnamed: 0": "trial"})
    ids = [t for t in meta.trial if TRIAL_RE.match(t)]
    ids.sort(key=lambda t: order.get(t, 10_000))
    # unscorable takes are still part of the performance, so keep them
    return [(session, t) for t in ids if os.path.exists(os.path.join(AUDIO_DIR, session, t + ".mp3"))
            or t in have]


KDF_ITER = 600_000
MIN_PASSPHRASE = 12


class Sealer:
    """AES-256-GCM under a PBKDF2 key. Each blob is iv(12) || ciphertext+tag.

    The blob's name is bound in as associated data, so encrypted files can't be
    swapped between items without the page noticing.
    """
    def __init__(self, passphrase):
        self.salt = secrets.token_bytes(16)
        kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=self.salt, iterations=KDF_ITER)
        self.aes = AESGCM(kdf.derive(passphrase.encode("utf8")))

    def seal(self, data, name):
        iv = secrets.token_bytes(12)
        return base64.b64encode(iv + self.aes.encrypt(iv, data, name.encode())).decode()


def encode(src, bitrate):
    """mp3 bytes straight from ffmpeg's stdout, so no plaintext file is written."""
    return sh(["ffmpeg", "-loglevel", "error", "-i", src, "-ac", "1", "-ar", "22050",
               "-b:a", bitrate, "-f", "mp3", "pipe:1"])


def write_blob(pkg, sealer, name, data):
    # Wrapped as a script rather than fetched: fetch() is blocked on file:// pages.
    with open(os.path.join(pkg, "audio", name + ".js"), "w") as fh:
        fh.write(f'(window.__ENC=window.__ENC||{{}})["{name}"]="{sealer.seal(data, name)}";\n')


def get_passphrase(a, out_dir, name):
    if a.generate_passphrase:
        words = secrets.token_urlsafe(24)                     # ~144 bits
        path = os.path.join(out_dir, f"{name}_passphrase.txt")
        os.makedirs(out_dir, exist_ok=True)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as fh:
            fh.write(words + "\n")
        print(f"passphrase written to {path} (not printed)")
        return words
    if a.passphrase_file:
        return open(a.passphrase_file).read().strip()
    if os.environ.get("SINGING_RATING_PASSPHRASE"):
        return os.environ["SINGING_RATING_PASSPHRASE"]
    if not sys.stdin.isatty():
        sys.exit("no passphrase: use --generate-passphrase, --passphrase-file or $SINGING_RATING_PASSPHRASE")
    p1 = getpass.getpass("Passphrase for this package: ")
    if getpass.getpass("Repeat: ") != p1:
        sys.exit("passphrases differ")
    return p1


def duration(path):
    out = sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path])
    return round(float(out.decode().strip() or 0), 3)


def build(pairs, trials, tr, pkg, repeats, seed, shuffle, title, sealer):
    os.makedirs(os.path.join(pkg, "audio"), exist_ok=True)
    rnd = random.Random(seed)
    meta_cache, items, key, stims, rec_bytes = {}, [], [], {}, {}
    codes = rnd.sample(range(1000, 10000), len(pairs) * 2 + 10)

    for session, tid in pairs:
        if session not in meta_cache:
            m = pd.read_csv(os.path.join(AUDIO_DIR, session, "data.csv")).rename(columns={"Unnamed: 0": "trial"})
            meta_cache[session] = m.iloc[0]
        first = meta_cache[session]
        gender, rngv, lang = first.voice_type, first.vocal_range, first.lang
        mt = TRIAL_RE.match(tid)
        kind = mt.group(1) or mt.group(3)
        n = int(mt.group(2)) if mt.group(2) else None
        block = KIND_BLOCK[kind]
        code = f"S{codes.pop()}"

        rec_src = os.path.join(AUDIO_DIR, session, tid + ".mp3")
        rec_bytes[code] = encode(rec_src, "96k")
        write_blob(pkg, sealer, code, rec_bytes[code])
        sp = stim_path(kind, n, gender, rngv, lang)
        stim_rel, sdur = None, 0
        if sp:
            if sp not in stims:
                sid = f"stim{len(stims) + 1:03d}"
                write_blob(pkg, sealer, sid, encode(sp, "128k"))
                stims[sp] = (sid, duration(sp))
            stim_rel, sdur = stims[sp][0], stims[sp][1]
        timing = stim_timing(kind, sdur)
        ui = "fi" if lang == "fi" else "eng"
        instr = {lg: [clean_html(tr["singing"][k][lg]).replace('<span id="stimcounter"></span>', "")
                      for k in INSTRUCTIONS[kind]] for lg in ("eng", "fi")}

        items.append({"code": code, "block": block, "kind": kind, "lang": ui,
                      "instructions": instr, "rec": code, "stim": stim_rel,
                      "heard": timing["heard"], "scales": BLOCK_SCALES[block]})
        row = trials[(trials.session == session) & (trials.trial_id == tid)]
        k = {"code": code, "session": session, "trial": tid, "block": block, "kind": kind,
             "userID": str(first.userID), "lang": lang, "voice": f"{gender}/{rngv}",
             "rec_duration_s": duration(rec_src), "repeat_of": ""}
        for m in ["pitch_error_note", "parsons_distance", "interval_error", "rhythmerror",
                  "tuning_accuracy", "key_deviation", "rhythmerror_delay"]:
            k[m] = row[m].iloc[0] if len(row) and m in row else None
        key.append(k)

    # hidden repeats for intra-rater reliability
    n_rep = int(round(len(items) * repeats))
    for src in rnd.sample(range(len(items)), n_rep):
        code = f"S{codes.pop()}"
        write_blob(pkg, sealer, code, rec_bytes[items[src]["code"]])   # fresh IV, new name
        items.append({**items[src], "code": code, "rec": code})
        key.append({**key[src], "code": code, "repeat_of": key[src]["code"]})

    task_id = os.path.basename(pkg) + "-" + str(seed)
    task = {"id": task_id, "title": title, "shuffle": shuffle, "scales": SCALES, "items": items}
    # Only what the start screen needs stays readable; none of it is about a participant.
    outer = {"v": 1, "id": task_id, "title": title, "n": len(items),
             "kdf": {"name": "PBKDF2", "hash": "SHA-256", "iter": KDF_ITER,
                     "salt": base64.b64encode(sealer.salt).decode()},
             "payload": sealer.seal(json.dumps(task, ensure_ascii=False).encode("utf8"), "task")}
    with open(os.path.join(pkg, "task.js"), "w", encoding="utf8") as fh:
        fh.write("window.TASK_ENC = " + json.dumps(outer) + ";\n")
    shutil.copy(TEMPLATE, os.path.join(pkg, "index.html"))
    key_path = pkg.rstrip("/") + "_key.csv"
    pd.DataFrame(key).to_csv(key_path, index=False)
    os.chmod(key_path, 0o600)   # it de-blinds the package
    return items


def write_jzip(pkg, name, title):
    """<name>.jzip for JATOS (Studies -> Import): a .jas study file plus the package
    as study assets. UUIDs derive from the name, so re-importing updates the study."""
    ns = uuid.uuid5(uuid.NAMESPACE_URL, f"mmbb/singing-expert-rating/{name}")
    jas = {"version": "3", "data": {
        "uuid": str(ns), "title": f"{title} [{name}]", "description": None,
        "groupStudy": False, "linearStudy": False, "allowPreview": False, "dirName": str(ns),
        "comments": None, "jsonData": None, "endRedirectUrl": None, "studyEntryMsg": None,
        "componentList": [{"uuid": str(uuid.uuid5(ns, "component")), "title": "rating",
                           "htmlFilePath": "index.html", "reloadable": True, "active": True,
                           "comments": None, "jsonData": None}],
        "batchList": [{"uuid": str(uuid.uuid5(ns, "batch")), "title": "Default", "active": True,
                       "maxActiveMembers": None, "maxTotalMembers": None, "maxTotalWorkers": None,
                       "allowedWorkerTypes": ["PersonalSingle", "Jatos", "PersonalMultiple"],
                       "comments": None, "jsonData": None}]}}
    out = pkg.rstrip("/") + ".jzip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{name}.jas", json.dumps(jas))
        for dp, _, fs in os.walk(pkg):
            for f in fs:
                z.write(os.path.join(dp, f), os.path.join(str(ns), os.path.relpath(os.path.join(dp, f), pkg)))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--user")
    g.add_argument("--session")
    g.add_argument("--sample", type=int, metavar="N", help="recordings per task block")
    ap.add_argument("--repeats", type=float, default=None, help="fraction repeated (default 0.1 for --sample, 0 otherwise)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--name", default=None)
    ap.add_argument("--out", default=OUT_DIR)
    pp = ap.add_mutually_exclusive_group()
    pp.add_argument("--passphrase-file")
    pp.add_argument("--generate-passphrase", action="store_true")
    ap.add_argument("--jatos", action="store_true", help="also write <name>.jzip for import into JATOS")
    a = ap.parse_args()

    trials = load_trials()
    if a.sample:
        pairs = pick_sample(trials, a.sample, a.seed)
        name, shuffle = a.name or f"sample{a.sample}_seed{a.seed}", True
        title = "Singing — expert ratings"
        repeats = 0.1 if a.repeats is None else a.repeats
    else:
        sessions = [a.session] if a.session else sorted(
            trials.loc[trials.userID.astype(str) == a.user, "session"].unique())
        if not sessions:
            sys.exit(f"no scored singing session for {a.user or a.session}")
        pairs = [p for s in sessions for p in session_items(s, trials)]
        name, shuffle = a.name or f"session_{re.sub(r'[^A-Za-z0-9_-]', '_', a.user or a.session)}", False
        title = "Singing — expert ratings (one participant)"
        repeats = a.repeats or 0.0

    passphrase = get_passphrase(a, a.out, name)
    if len(passphrase) < MIN_PASSPHRASE:
        sys.exit(f"passphrase must be at least {MIN_PASSPHRASE} characters")
    pkg = os.path.join(a.out, name)
    if os.path.exists(pkg):
        shutil.rmtree(pkg)
    items = build(pairs, trials, load_translations(), pkg, repeats, a.seed, shuffle, title,
                  Sealer(passphrase))
    size = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(pkg) for f in fs)
    print(f"{pkg}/index.html  ({len(items)} items, {size / 1e6:.1f} MB)")
    print(f"{pkg}_key.csv     (keep this; it de-blinds the items. Never send it)")
    print("package is encrypted; send the passphrase separately from the package")
    if a.jatos:
        print(f"{write_jzip(pkg, name, title)}  (import in JATOS: Studies -> Import; no key or passphrase inside)")



if __name__ == "__main__":
    main()
