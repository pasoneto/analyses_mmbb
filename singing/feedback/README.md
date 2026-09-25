# Singing: expert rating task (`make_rating_task.py`)

Builds a folder an expert opens offline (`index.html`, no server needed). For each
recording they see the instructions the participant saw, in the participant's
language with an English translation. They can play the stimulus, the
participant's recording, and both together with the stimulus at its original
timing. Then they rate the singing on 1–7 scales:

| block | scales |
|---|---|
| single tones | pitch accuracy, overall |
| melodies, songs | pitch accuracy, contour, intervals, rhythm/timing, overall |

There is also an "unusable recording" flag and a comment box. Scales are
defined in `SCALES` / `BLOCK_SCALES` at the top of the script.

**Blind by design.** The package contains no automatic scores, pitch plots or
participant IDs, only item codes like `S5401`. `<name>_key.csv` sits next to
the package folder. It maps each code to its session/trial and the pipeline's
scores for the later expert-vs-algorithm comparison. Don't send it to raters.

```bash
python3 feedback/make_rating_task.py --sample 12 --name pilot         # 12 per block across participants
python3 feedback/make_rating_task.py --user <userID> --name p_<id>   # one participant's whole session
```

- `--sample N`: N recordings per block. At most one per participant per
  block, stratified over quintiles of the pipeline's `pitch_error_note` so
  the full range is heard. Adds 10% hidden repeats (`--repeats`) for
  intra-rater reliability. Each rater gets their own reproducible shuffled
  order.
- `--user` / `--session`: every recording in the order the participant did
  it, not shuffled and with no repeats. Unscorable takes are included, since
  they are part of the performance.
- Takes under 1 s are left out of `--sample` (see below).

Rater workflow: open the JATOS study link, enter a rater ID and the
passphrase, then rate. Ratings go to JATOS as the rater works (see below), and
the browser also keeps a copy so a reload resumes. The page runs only inside
JATOS. Opened any other way, it asks for the study link, because it has
nowhere else to save.
For the novel song the key holds the mean of the three repetition scores,
because the expert rates the whole take.

### Running it on JATOS

`--jatos` also writes `<name>.jzip`, which you import with **Studies → Import**
in JATOS. It contains the encrypted package and one component (`index.html`),
but no key or passphrase. When the page runs inside JATOS it loads `jatos.js`.
Every save also calls `jatos.submitResultData` with the rater's full state,
overwriting each time, so the server always has the latest ratings. The last
screen gets a **Submit and finish** button that calls `jatos.endStudy`.
Raters no longer download anything: JATOS holds the record. Each response
also records how many times each player was used and the time spent.

The result data is JSON: `{task, rater, updated, n_done, n_items, order,
responses}`, with `responses[code].ratings` holding the 1–7 scores. Join it to
`<name>_key.csv` on the item code. Give each rater their own Personal Single
link, and send the passphrase separately.

### Encryption and sharing

Every package is encrypted, and there is no plaintext option. The item list
and every audio file are AES-256-GCM encrypted. The key is derived from a
passphrase with PBKDF2-SHA256 at 600,000 iterations, and each file is bound to
its own name. The rater enters the passphrase on the start screen, and the
page decrypts in memory. Decrypted audio is never written to disk, and only
the current and next items are held. Readable outside the encryption are only
the task id, the title, the item count and the salt. Audio goes from ffmpeg
straight into the encryptor, so building a package never writes a plaintext
copy.

Passphrase: `--generate-passphrase` writes a random 32-character one to
`<name>_passphrase.txt` (mode 600, not printed). Alternatives are
`--passphrase-file`, `$SINGING_RATING_PASSPHRASE`, or the interactive prompt
(at least 12 characters). Keep it out of shell history, so don't pass it on
the command line.

To share: zip the package folder only, upload it to JYU storage shared with
**named people**, and send the passphrase by a **different channel** (for
example a Teams chat, if the package went by OneDrive). Never send `_key.csv`
or `_passphrase.txt` together with the package. Both are owner-read-only.

This protects a package that is copied or leaked. It does not protect against
a rater who has the passphrase. Whether recordings may be shared with raters
at all is a question for the data protection officer (tietosuoja@jyu.fi). The
privacy notice says raw audio is not stored and data are not disclosed to
outsiders.

## Too-short takes are not scored

`run.m` returns numbers for near-empty recordings. For example, a 0.13 s clip
gets a 9.96 st pitch error. **644 scored trials across 41 sessions are
recordings under 1 s**, and those scores are also in `final_features/singing.csv`.
`--sample` leaves out any take under `MIN_REC_S = 1.0` s, so raters are not
shown empty clips. `--user` / `--session` keep them, because they are part of
that participant's performance.

## Stimuli

`mmBB/songs/singing` has no `TimeItIs` (the English new song), so stimuli
are read from `processing/mmbb-mb-singing/analysis_scripts_for_subjdir/singing`,
which has them all (override with `SINGING_STIM_DIR`). The stimulus timing within each recording
(used by "play recording with the stimulus") follows `singing.html` and `gen_model_dirs.m`:

- sing-back: the target starts at the stimulus duration + 1 s;
- sing-along: the stimulus plays at 0 and at the stimulus duration + 1 s, and
  the second play is the target;
- songs: a 3 s count-in before the first play;
- new song: three plays, 1 s apart.

For the familiar song from memory nothing was played. The rater gets the
song as a reference melody instead.
