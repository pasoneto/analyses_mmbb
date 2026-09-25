function out = safe_singing_accuracy(varargin)
% Error-tolerant wrapper around singing_accuracy.
%
% Roughly a third of the recordings in the JATOS export are unusable for scoring:
% the participant pressed Next immediately, sang nothing, or the browser wrote a
% sub-second blob. singing_accuracy has no guard for those and throws from inside
% melodymatching_singalong (empty amplitude threshold range, all-NaN pitch, dtw on
% an empty vector). Because process_subjectdir scores 39 trials in sequence, one
% such trial would discard the other 38.
%
% Returning [] here matches what process_subjectdir already stores for a missing
% stimulus file, so downstream collection treats "unscorable" and "not recorded"
% the same way.
    try
        out = singing_accuracy(varargin{:});
    catch err
        fprintf('    singing_accuracy failed (%s): %s\n', err.identifier, err.message);
        out = [];
    end
end
