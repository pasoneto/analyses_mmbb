function min_idx = pick_best_delay(tmp)
% Choose which of the three delay hypotheses fitted the recording best.
%
% process_subjectdir scores each song against three assumed start offsets and
% keeps whichever gives the lowest mean of pitch error scores 1-4. The original
% indexed tmp{1..3}.pitcherror directly, which errors as soon as any hypothesis
% returned [] -- now possible, since safe_singing_accuracy returns [] for an
% unscorable recording. Hypotheses that produced nothing are simply not
% candidates; if none did, [] propagates and the caller stores NaN.
    scores = nan(1, numel(tmp));
    for k = 1:numel(tmp)
        if ~isempty(tmp{k}) && isfield(tmp{k}, 'pitcherror') && numel(tmp{k}.pitcherror) >= 4
            scores(k) = mean(tmp{k}.pitcherror(1:4));
        end
    end
    if all(isnan(scores))
        min_idx = [];
    else
        [~, min_idx] = min(scores);
    end
end
