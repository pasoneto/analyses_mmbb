function ok = annot_ok(a, label)
% True when a manual annotation exists for this stimulus.
%
% annot_* cells are indexed by (lang, gender, range) and one of the 132 is
% empty: "Happy Birthday Female Low.txt" is a 0-byte file in the source
% Annotations/, so annot_famsong{en,Female,Low} has no MIDI note and no onsets.
% process_subjectdir then read annotation(1) off an empty array and threw
% MATLAB:badsubscript, losing every other trial in the session along with it.
%
% Guarding here lets an English/Female/Low participant keep their tones, tone
% sequences and novel song, and lose only Happy Birthday -- which genuinely
% cannot be scored without ground truth to score it against.
    ok = ~isempty(a);
    if ~ok
        fprintf('    no annotation for %s; skipping (see annot_ok.m)\n', label);
    end
end
