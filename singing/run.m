function run(audio_dir, out_csv, fix_stimulus_bugs)
% Batch driver: score every extracted singing session and write one long CSV.
%
% Mirrors tap/run.m and movement/run.m: called from features.py, reads the
% subject directories that processBatteries/singing.py wrote, writes a flat
% table that calculate_scores.py turns into final_features/singing.csv.
%
% One row per (session, trial, metric). The nested per-sample fields of
% singing_accuracy (pitch/temp/amp/onset traces, hundreds of thousands of
% samples per session) are deliberately not written -- only the scalar scores
% the pipeline actually aggregates.
%
% Resumable: sessions already present in out_csv are skipped, so an interrupted
% run continues where it stopped. Delete out_csv to force a full rescore.

    if nargin < 1 || isempty(audio_dir)
        audio_dir = fullfile('..','..','..','..','..','data','processed','stage2','singing_audio');
    end
    if nargin < 3 || isempty(fix_stimulus_bugs)
        fix_stimulus_bugs = false; % see process_subjectdir.m / README.md
    end
    if nargin < 2 || isempty(out_csv)
        out_csv = fullfile('..','..','..','..','..','data','processed','stage2','singing_metrics.csv');
    end

    here = fileparts(mfilename('fullpath'));
    addpath(fullfile(here,'utils'));
    % process_subjectdir load()s all_annot / all_dur / getModelF0 by relative
    % path, so it has to run from utils/.
    old = cd(fullfile(here,'utils'));
    cleanup = onCleanup(@() cd(old));

    subjects = dir(fullfile(audio_dir,'*'));
    subjects = subjects([subjects.isdir] & ~ismember({subjects.name},{'.','..'}));
    fprintf('found %d subject directories (fix_stimulus_bugs=%d)\n', numel(subjects), fix_stimulus_bugs);

    done = strings(0,1);
    if isfile(out_csv)
        try
            prev = readtable(out_csv, 'TextType','string');
            done = unique(prev.session);
            fprintf('resuming: %d sessions already scored\n', numel(done));
        catch
            fprintf('could not read existing %s, rescoring all\n', out_csv);
        end
    end

    for s = 1:numel(subjects)
        name = subjects(s).name;
        if ismember(string(name), done)
            continue
        end
        subj_path = fullfile(audio_dir, name);
        fprintf('[%d/%d] %s\n', s, numel(subjects), name);
        t0 = tic;
        try
            r = process_subjectdir(subj_path, fix_stimulus_bugs);
        catch err
            fprintf('  FAILED: %s | %s\n', err.identifier, err.message);
            continue
        end
        rows = flatten_subject(r, name);
        if isempty(rows)
            fprintf('  no scorable trials\n');
            continue
        end
        append_rows(out_csv, rows);
        fprintf('  %d metric rows in %.0fs\n', height(rows), toc(t0));
    end
    fprintf('done -> %s\n', out_csv);
end


function rows = flatten_subject(r, session)
% Pull the scalar scores out of the nested retval struct.
    rows = table();
    add = @(tbl, trial, data) [tbl; metrics_table(session, trial, data)];

    for rep = 1:numel(r.novsong_data)
        rows = add(rows, sprintf('novsong_rep%d', rep), get_cell(r.novsong_data, rep));
    end
    if isfield(r,'famsong_along_data'),  rows = add(rows,'famsong_along',  r.famsong_along_data);  end
    if isfield(r,'famsong_memory_data'), rows = add(rows,'famsong_memory', r.famsong_memory_data); end
    for k = 1:numel(r.toneseq_data)
        rows = add(rows, sprintf('toneseq%d', k), get_cell(r.toneseq_data, k));
    end
    for k = 1:numel(r.toneseqrep_data)
        rows = add(rows, sprintf('toneseqrep%d', k), get_cell(r.toneseqrep_data, k));
    end
    for k = 1:numel(r.tone_data)
        rows = add(rows, sprintf('tone%d', k), get_cell(r.tone_data, k));
    end
    for k = 1:numel(r.tonerep_data)
        rows = add(rows, sprintf('tonerep%d', k), get_cell(r.tonerep_data, k));
    end
end


function v = get_cell(c, k)
    if iscell(c) && numel(c) >= k, v = c{k}; else, v = []; end
end


function t = metrics_table(session, trial, d)
% The eight pitcherror slots are positional in melodymatching_singalong; the
% names here follow that file's own numbered comments (steps 10-18).
    t = table();
    if isempty(d) || ~isfield(d,'pitcherror'), return, end
    names = { ...
        'pitch_error_weighted',        'amplitude-weighted mean abs error, no segmenting, no detrend'; ...
        'pitch_error_weighted_detrend','same, linear trend removed'; ...
        'pitch_error_note',            'per-note median error, no detrend'; ...
        'pitch_error_note_detrend',    'per-note median error, detrended'; ...
        'parsons_distance',            'contour (up/down/same) mismatch count'; ...
        'interval_error',              'mean abs deviation of sung intervals from model'; ...
        'tuning_accuracy',             'weighted mean resultant vector length, template-free'; ...
        'key_deviation',               'signed semitone offset of the rendition key'};
    vals = d.pitcherror(:);
    metric = {}; value = [];
    for k = 1:min(numel(vals), size(names,1))
        metric{end+1,1} = names{k,1};  %#ok<AGROW>
        value(end+1,1)  = vals(k);     %#ok<AGROW>
    end
    for f = {'rhythmerror','rhythmerror_singalong','rhythmerror_delay'}
        if isfield(d, f{1}) && isscalar(d.(f{1}))
            metric{end+1,1} = f{1};        %#ok<AGROW>
            value(end+1,1)  = d.(f{1});    %#ok<AGROW>
        end
    end
    % pitcherror_per_note is abs(pe5) and pitcherror(3) is its mean, so the mean
    % adds nothing. The note count does: it is the QC handle on how much of the
    % melody actually survived amplitude thresholding and outlier removal.
    if isfield(d,'pitcherror_per_note') && ~isempty(d.pitcherror_per_note)
        metric{end+1,1} = 'n_notes_scored';
        value(end+1,1)  = numel(d.pitcherror_per_note);
    end
    if isempty(metric), return, end
    t = table(repmat(string(session), numel(metric), 1), ...
              repmat(string(trial),   numel(metric), 1), ...
              string(metric), value, ...
              'VariableNames', {'session','trial','metric','value'});
end


function append_rows(out_csv, rows)
% Append incrementally so an interrupted run keeps what it already scored.
    d = fileparts(out_csv);
    if ~isempty(d) && ~isfolder(d), mkdir(d); end
    if isfile(out_csv)
        writetable(rows, out_csv, 'WriteMode','append', 'WriteVariableNames', false);
    else
        writetable(rows, out_csv);
    end
end
