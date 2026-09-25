function estimate = find_model_estimate(model, model_name)
% Look up a model F0 trajectory in modelF0.mat by "Song/Gender/Range" name.
%
% Replaces the inline
%   model(find(contains(arrayfun(@(x) x.name, model,'un',0), model_name))).estimate
% which had two problems:
%
%   1. TimeItIs -- the English novel song -- is stored as ".../Hi" while every
%      other song uses ".../High", because the names come from the stimulus
%      filenames and that one set was named differently. `contains` then found
%      nothing, `model([])` errored, and process_subjectdir threw before it
%      scored anything, losing the whole session. Affects English participants
%      who chose the high vocal range (6 sessions in the current export).
%
%   2. `contains` is a substring test, so 'ToneSequences/X/Y_1' also matched
%      'ToneSequences/X/Y_10'. That returned a 1x2 struct array whose .estimate
%      MATLAB silently reduced to the first element. It picked the right one
%      only because dir() sorts '_1' before '_10'. Matching exactly first makes
%      that intentional rather than lucky; the selected entry is unchanged.
%
% Falling back rather than renaming the stored names keeps modelF0.mat exactly
% as the colleague shipped it.
    names = arrayfun(@(x) x.name, model, 'un', 0);

    idx = find(strcmp(names, model_name), 1);
    if isempty(idx)
        idx = find(contains(names, model_name), 1);
    end
    if isempty(idx)
        alt = regexprep(model_name, '/High$', '/Hi');   % TimeItIs
        if strcmp(alt, model_name)
            alt = regexprep(model_name, '/Hi$', '/High');
        end
        idx = find(strcmp(names, alt), 1);
        if ~isempty(idx)
            fprintf('    model name %s not found, using %s\n', model_name, alt);
        end
    end
    if isempty(idx)
        error('find_model_estimate:notFound', ...
              'no model F0 entry matching "%s"', model_name);
    end
    estimate = model(idx).estimate;
end
