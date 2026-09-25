# Singing battery — feature extraction

Scores each participant's sung recordings against the model renditions they
heard, producing pitch-accuracy, tuning and rhythm measures per task block.

Ported from `processing/mmbb-mb-singing/` (Jaakko Kauramäki, 2025-12-17),
which scored one hand-assembled directory of mp3s at a time. The work here was
to get the pipeline's own data into the shape that code expects, make it
survive real (often partial) sessions, and land the output in the same long
format as every other battery.

## Chain

```
data/raw/singing/study_result_*/comp-result_*/data.txt
  │  processBatteries/singing.py        (stage 2)
  ├─► stage2/singing.csv                     one row per recorded trial
  └─► stage2/singing_audio/<session>/        39 mp3s + data.csv per session
        │  run.m -> utils/process_subjectdir.m   (MATLAB)
        └─► stage2/singing_metrics.csv       one row per session/trial/metric
              │  calculate_scores.py
              ├─► final_features/singing.csv        per participant, long format
              └─► final_features/singing_trial.csv  per trial
```

`second_stage.py` picks up `processBatteries/singing.py` automatically;
`feature_extraction_stage.py` already lists `singing` in `FEATURE_BATTERIES`.
No edits to `run_all.py` were needed.

## Where the audio was

There were no audio files in the export. Every recording is inline in the trial
JSON: `html-audio-response` trials carry the browser's WebM/Opus blob
base64-encoded in `response` — 1.7 GB of it across the export, which is why
`first_stage.py` special-cases singing and reads only the JATOS metadata. This
stage therefore reads `data/raw/singing` directly rather than `stage1/singing.csv`.

Two decoders (ffmpeg and PyAV) agree exactly on every file, and the decoded
length matches the trial `rt` at a constant ~130 kbps, so nothing is truncated.

The `wav` field on each recording trial points at the model stimulus, e.g.
`./songs/singing/PaljonOnneaVaan/Male/Mid.mp3`. That one path supplies the
`voice_type`, `vocal_range` and `lang` that `process_subjectdir.m` needs.
Language is taken from the song name rather than the trial's own `lang` field,
which says `eng` where the MATLAB's `lang_list={'en','fi'}` expects `en`. The
stimulus is what `annot_famsong` / `annot_novsong` are indexed by, so the
stimulus wins where both exist.

90 of the 390 recorded sessions stopped after the tone tasks and never reached a
song, so no stimulus reveals their language; those fall back to the trial field.
They have no song trials to score, so the language only has to be a valid index
— but without the fallback they were dropped from scoring entirely.

## What's in the export

As of the 2026-08-28 re-export:

| | |
|---|---|
| component results | 1,293 |
| sessions with >=1 recording | 540 |
| all 39 trials present | 341 |
| unique participants | 379 raw -> **385** after the ID remap |
| embedded audio | 1.8 GB base64 -> 2.0 GB of mp3 |

Median recording durations line up with the stimuli (single tones 4.0 s against
a 1.4 s tone, tone sequences 5.3 s, famsong 16.8 s, novsong 53.8 s), so the
recordings are real takes rather than click-throughs. Resolved from the stimulus:
`fi` 309 / `en` 81; `Female` 299 / `Male` 91; `Mid` 224 / `Low` 108 / `High` 58.

### Scored

537 of the 540 sessions score. The three that don't are `test_01` pilot sessions
holding one or two recordings. 198,504 metric rows over 41 scored trial units and
12 metrics.

`final_features/singing.csv` (2026-09-25): **21,531 rows, 333 participants, 60
sub_items**, `startDateJATOS` populated on every row, after the account
exclusions and the unusable-take filter below.

### Device-test sessions are excluded

17 participants were microphone checks, not people doing the task -- the mahku
team ran the battery under names like `testi_tabl_ja_sennheiser_hiljaa`
("tablet and sennheiser, quiet"), `test_1212_yoga_tbone_gain90`,
`testi_tabl_ja_rikkinaiset` ("...and the broken ones"). Mic testing happens only
on singing, so `calculate_scores.py` drops them here rather than at pipeline
level; the test-like ids in `tap.csv` / `movement.csv` / `mbema.csv` are a
different thing and are untouched.

The pattern is `^test[i]?_`, anchored and requiring the separator. Every real id
is a uuid, a number, or a `BUS*`/`ID*` code, and none begins with `test_` or
`testi_`, so nothing real is caught. The excluded ids are written to
`final_features/singing_excluded_participants.csv` so the exclusion is auditable
rather than invisible, and `verify_singing.py` asserts the pattern still matches
exactly those 17 and no real participant.

`singing_metrics.csv` keeps every session, so the exclusion is reversible
without rescoring.

### Unusable takes are dropped before aggregation

`run.m` returns numbers even for near-empty recordings. A 0.13 s clip scores a
9.96 st pitch error, and **644 scored trials across 41 sessions (24
participants) were recordings under 1 s**: aborted takes or failed recordings,
not performances. They went into the block medians. `calculate_scores.py` now
drops any take shorter than `MIN_REC_S = 1.0` s, using `duration_s` from
`stage2/singing.csv`.

It also stops pooling retries. A study result can hold several sessions
(component results) when a participant restarts the battery. Aggregation is by
study result, so both takes were pooled. Two study results did this:

- `31007`: a normal session plus a retry in which all 39 takes were under 1 s.
  The duration filter removes the retry.
- `13609` (lukilapsi): the participant sang the 8 single tones, restarted, and
  sang everything, so the tones counted twice.

When a trial appears in more than one session of a study result, only the later
session's take is kept. That is the same "last take wins" rule `singing.py`
applies within a session. Trials only one session has are all kept, and the
duration filter runs first, so an empty retry cannot displace a real take.

Both filters run after the account exclusions. Every dropped trial is listed,
with its reason, in `final_features/singing_excluded_trials.csv`.
`singing_metrics.csv` is untouched, so both filters are reversible without
rescoring. `verify_singing.py` asserts that no scored take is under 1 s and
that no trial is pooled across sessions.

Effect, compared with the same code and inputs without the filter:
- **Participants:** 333 before and after, with nobody lost.
- **Participant-blocks:** 19 disappear because every take in them was too short.
- **Block scores:** 460 change, across 21 participants.
- **Group level:** medians move by at most 0.02 st.
- **Reliability:** Spearman-Brown across blocks (as in `make_validation_report.py`)
  falls slightly: pitch error 0.852→0.851, tuning 0.883→0.879, contour
  0.693→0.685, rhythm 0.441→0.428. A session of empty takes is uniformly bad
  in every block, which inflated block-to-block consistency a little.
  The pre-fix outputs are kept as `*_backup_pre_shortfix_2026-09-25.csv`.

## Output

`final_features/singing.csv` uses the same columns as `tap.csv` and `mbema.csv`
(`userID, studyID, startDateJATOS, score, sub_item, questionnaire`), with
`sub_item = <block>_<metric>` over five blocks — `singletone`, `toneseq`,
`famsong_memory`, `famsong_along`, `novsong` — and twelve metrics, so 60
sub_items per participant.

Blocks aggregate by **median** across trials: the per-trial error distributions
have a long right tail, and a handful of trials return 20+ semitone errors where
pitch tracking locked onto an octave or onto breath noise.

The metric names map onto the positional `pitcherror(1..8)` of
`melodymatching_singalong.m` (its own numbered steps 10–18):

| metric | |
|---|---|
| `pitch_error_weighted` | amplitude-weighted mean absolute error, no segmenting |
| `pitch_error_weighted_detrend` | same, linear trend removed |
| `pitch_error_note` | per-note median error |
| `pitch_error_note_detrend` | per-note, detrended |
| `parsons_distance` | contour (up/down/same) mismatch count |
| `interval_error` | mean absolute deviation of sung intervals from the model |
| `tuning_accuracy` | weighted mean resultant vector length — template-free |
| `key_deviation` | signed semitone offset of the rendition's key |
| `rhythmerror` | fraction of DTW steps that stalled |
| `rhythmerror_singalong` | same, computed without trimming |
| `rhythmerror_delay` | participant's lag behind the model, seconds |
| `n_notes_scored` | QC: notes surviving thresholding and outlier removal |

Two are degenerate on single tones and are best ignored for the `singletone`
block: `pitch_error_note_detrend` is 0 by construction (detrending one point),
and `interval_error` is NaN (no interval exists).

## Changes to the MATLAB

`utils/` is the colleague's code with the changes below. **All of them are
behaviour-preserving**: on `modeldir_fi_female_mid`, the vendored code and the
original agree on 702/702 scalar values bit-for-bit.

Crashes, fixed:

1. `disp(['toneseq' num2str(seq) '.mp3' not found'])` (×4) — the stray quote
   makes `not` and `found` parse as undefined variables, so the *missing-file*
   branch threw instead of warning. Since most sessions are partial, this was
   the common path.
2. The single-tone loop wrote its placeholders to `tone_data{seq}` using the
   tone-sequence loop's counter, left at 10 — overwriting past the 8 tones and
   leaving the real slot empty.
3. `model(find(contains(...)))` found nothing for `TimeItIs/*/High`: that song
   alone is stored as `.../Hi`, so `model([])` threw and the whole session was
   lost. 6 sessions. Now `find_model_estimate.m`, which matches exactly first
   and falls back across the `High`/`Hi` spelling.

Robustness, added:

4. `safe_singing_accuracy.m` wraps each of the 13 scoring calls. Roughly a third
   of recordings are unscorable (sub-second, silent, all-NaN pitch) and throw
   from inside `melodymatching_singalong`; one such trial used to discard the
   other 38. `pick_best_delay.m` does the same for the three-delay selection,
   which indexed `tmp{k}.pitcherror` unguarded.
5. The novsong cut is clamped to the recording length, so a participant who
   stopped early yields a short clip rather than an index error.

`find_model_estimate.m` also makes the model lookup exact-first. `contains` is a
substring test, so `ToneSequences/X/Y_1` matched both `Y_1` and `Y_10`; MATLAB
silently reduced the resulting 1×2 struct to its first element, which was right
only because `dir()` sorts `_1` before `_10`. The selected entry is unchanged.

## A re-export reverted a hand-applied participant-ID fix

A misconfigured mahku tablet stamped `ID106` on **90 study results belonging to
six different participants**, across four batteries. The correction had at some
point been edited into `data/raw/singing` by hand; the 2026-08-28 re-export
overwrote that directory and took the correction with it, which would have
collapsed seven participants into one.

Anything written into `data/raw` is temporary by definition — that is precisely
what JATOS overwrites — so the mapping now lives in the repo as
`id_remap.csv` + `id_remap.py`, and is applied on every read:

- `first_stage.py` applies it to every battery, after `tag_lostID` so it wins.
- `processBatteries/singing.py` applies it itself, because `first_stage.py`
  skips singing's trial data.

Re-exporting any battery is now harmless. The other three batteries were in fact
**never corrected at all** — `rhythm` (72 results), `mbema` (6) and
`emotion_old` (6) still said `ID106` in the current export and in every previous
pipeline run, so this fixes them for the first time.

### How the mapping was established

The 90 sessions cluster, by JATOS `startDate`, into exactly **six visits** —
each 14–21 minutes long, each containing exactly one mbema, one emotion_old, one
singing and twelve rhythm results, each separated from the next by days:

| visit | study results | participant |
|---|---|---|
| 2025-09-12 | 37467–37481 | ID108 |
| 2025-09-25 | 37603–37617 | ID109 |
| 2025-09-26 | 37618–37632 | ID110 |
| 2025-10-09 | 38041–38068 | ID115 |
| 2025-10-10 | 38124–38156 | ID111 |
| 2025-10-23 | 38554–38568 | ID117 |

That grouping is a property of the data and can be re-derived at any time.

**The labels are weaker than the grouping.** Which participant each visit belongs
to comes from the earlier hand correction, preserved in `logs/mahku.csv` (matched
on `startDateJATOS`) and in the directory names left by the previous singing
extraction. Those two agree — but both descend from the same hand edit, so they
are one source, not two. If that edit was wrong, the labels are wrong; the
visit grouping would still hold. Worth confirming against the mahku session
records if any exist.

Keyed on `study_result` alone: JATOS ids are unique across studies (verified —
no id is shared by two batteries), and the raw userID is `ID106` for all 90 rows,
so it cannot disambiguate them.

## One annotation is missing from the source material

`Annotations/HappyBirthday/Female/Happy Birthday Female Low.txt` is a **0-byte
file** — one of the 132 annotation files, empty in the colleague's original too.
So `annot_famsong{en,Female,Low}` has no MIDI note and no onsets, and
`process_subjectdir` read `annotation(1)` off an empty array and threw
`MATLAB:badsubscript`, taking the whole session down with it — all 39 trials
lost because one of them had no ground truth.

`annot_ok.m` now guards every stimulus block, so those participants keep their
tones, tone sequences and novel song and lose only Happy Birthday, which
genuinely cannot be scored without an annotation to score it against.

This is a data gap, not a code defect: **Jaakko needs to annotate that stimulus**
before English/Female/Low participants can have famsong scores. Until then their
`famsong_memory_*` and `famsong_along_*` sub_items are absent.

## Two stimulus-timing bugs — left off by default

Both are in the colleague's code and both change scores, so they are behind
`fix_stimulus_bugs` (`SINGING_FIX_STIMULUS_BUGS=1`), **default off**, so output
stays comparable with results produced by the original script. Worth raising
with Jaakko before turning on.

**(A) novsong is cut with `dur_famsong`, not `dur_novsong`.** `dur_novsong` is
loaded and never used. The Finnish durations happen to coincide, so only English
sessions are affected — by 0.5–1.5 s per repetition, and the error accumulates,
reaching ~4.5 s by the third repetition of a ~17 s segment. 53 of the 81 English
sessions recorded a novsong and are affected.

**(B) the tone-sequence delay reads `dur_toneseq(gender,pitch)`** — two
subscripts into a 2×3×10 array, which linear-indexes to sequence 1 every time.
The delay is wrong for 9 of the 10 sequences, by up to 1.25 s. It feeds only
`rhythmerror_delay`, so no pitch score is affected, but that metric is
unreliable for `toneseq` as it stands — across all 340 sessions with a tone
sequence, both languages.

## data_examples.mat does not reproduce

Scoring `modeldir_fi_female_mid` with the **colleague's own untouched code** on
this machine matches the shipped `data_examples.mat` on only 144/451 values.
The pitch trace is 1–2 frames shorter than the reference on every trial, at a
23 ms hop — i.e. the `modeldir_*` mp3s here are a few tens of milliseconds
shorter than the ones that produced `data_examples.mat`. That points at the
stimulus files (a re-run of `gen_model_dirs.m`, or a different mp3 encoder),
not at the code, and it predates every change made here.

This does not affect participant scoring, which compares real recordings against
the fixed `modelF0.mat`. But it means `data_examples.mat` cannot be used as a
golden master. Worth asking Jaakko which stimulus set produced it.

## Verifying

    python3 verify_singing.py            # extraction + model-lookup checks, no MATLAB
    python3 verify_singing.py --matlab   # also re-run the equivalence check

The fast checks assert that all 968 component results still parse, that all 390
recorded sessions resolve a (lang, gender, range) the annotations can be indexed
by, and that every model name `process_subjectdir` can construct is findable.
`--matlab` scores `modeldir_fi_female_mid` with both the vendored code and the
colleague's original and asserts they agree bit-for-bit. Run it after touching
anything in `utils/`.

## Running

```bash
python3 processBatteries/singing.py     # extract audio (~20 min first time)
FEATURE_BATTERIES=singing python3 feature_extraction_stage.py
```

Both stages are resumable. `singing.py` skips a session whose mp3s are already
on disk (`SINGING_FORCE_REEXTRACT=1` overrides); `run.m` appends as it goes and
skips sessions already in `singing_metrics.csv`. Scoring costs ~25–30 s per
session — about 3 h for the current 390. `SINGING_SKIP_MATLAB=1` re-aggregates
existing metrics without rescoring.

Note that `process_subjectdir` writes `novsong_rep1..3.mp3` into the subject
directory it is scoring, so those directories are not read-only inputs.

The MATLAB install here uses a **network licence**. When the licence server is
unreachable, `matlab -batch` fails with License Manager Error -15 and nothing is
scored. `features.py` treats that as a skip rather than a stage failure, so the
rest of `feature_extraction_stage.py` still completes; re-run once the licence is
reachable and `run.m` resumes from `singing_metrics.csv`.

## Why this one still needs MATLAB

`movement` and `tap` were ported to Python (`feature_extraction/python_port/`)
and verified against a golden master. Singing is harder to follow them:
`melodymatching_singalong.m` is built on Audio Toolbox `pitch(Method='PEF')` and
`acousticLoudness` (ISO 532-1 time-varying loudness). The first has no
equivalent in librosa (`pyin`/`yin` are different estimators, not different
implementations); the second is a full psychoacoustic loudness model. A port
would produce *a* set of singing features, but not ones provably equal to these,
so it could not be verified the way the other two were — and there is no golden
master to verify against (see above).

If a port is wanted, the tractable route is to replace the pitch and loudness
front end wholesale, keep steps 2–18 of `melodymatching_singalong.m` (all plain
numpy: thresholding, `interp1`, DTW, detrend, circular statistics), and treat it
as a new measure to be correlated against the MATLAB output rather than as a
drop-in replacement. `feature_extraction/python_port/matlab_compat.py` already
has the `interp1`/`quantile`/`filtfilt` semantics that would be needed.
