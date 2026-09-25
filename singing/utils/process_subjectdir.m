function retval=process_subjectdir(inputdir, fix_stimulus_bugs)
% Processes one MMBB singing task data directory (with mp3 versions of 
% songs instead of *.opus; e.g. toneseqrep1.mp3, famsong_along.mp3, ...)
% 
% - cuts famsong to parts (rep1, rep2, rep3) using exact durations of
%   stimuli
% - returns all features in retval struct
%
% 2025-12-17 hacked together based on earlier scripts by
%            jaakko.kauramaki@helsinki.fi

% example inputdir
%inputdir='C:\Users\jaakko\Documents\mmbb_laulu\data\lotta\phase2\1017';  

% fix_stimulus_bugs (default false) toggles two stimulus-timing defects found
% while wiring this into the MMBB pipeline. Default is false so output stays
% comparable with results produced by the original script; pass true for the
% timing the stimulus tables actually describe. See ../README.md.
%   (A) novsong is cut into its three repetitions using dur_famsong instead of
%       dur_novsong. Finnish durations coincide, so only English sessions are
%       affected -- by 0.5-1.5 s per repetition, accumulating to as much as
%       4.5 s by the third.
%   (B) the tone-sequence delay reads dur_toneseq(gender,pitch): two subscripts
%       into a 2x3x10 array, which linear-indexes to sequence 1 every time. The
%       delay is therefore wrong for 9 of the 10 sequences, by up to 1.25 s.
%       It feeds only out.rhythmerror_delay, so no pitch score changes.
if nargin < 2 || isempty(fix_stimulus_bugs)
    fix_stimulus_bugs = false;
end

load('getModelF0/modelF0.mat') % modelF0 contains precalculated pitch F0 
                               % trajectories using the same settings as
                               % melodymatching_singalong.m uses

load all_dur % dur_* contain stim durations; 
             % order idx_lang,idx_gender,idx_pitch (2x2x3 for songs) 
             % or simpler idx_gender,idx_pitch,stim_number 
             % (2x2xN for singletone/toneseq)
load all_annot % annot_* contains annotations, first value MIDI note, then 
               % manually marked note onsets in seconds
               % same order as in all_dur

gender_list={'Male','Female'};
pitch_list={'Low','Mid','High'};
lang_list={'en','fi'};

novsong_names={'TimeItIs','KelloLaulu'};
famsong_names={'HappyBirthday','PaljonOnneaVaan'};

bdaynotes=[0 0 0 0 ... # ccc c
    2 2 2 2 ... # d
    0 0 0 0 ... # c
    5 5 5 5 ... # f
    4 4 4 4 ... # e
    4 4 4 4 ... # ...
    0 0 0 0 ... # ccc c
    2 2 2 2 ... # d
    0 0 0 0 ... # c
    7 7 7 7 ... # g
    5 5 5 5 ... # f
    5 5 5 5 ... # ...
    0 0 0 0 ... # ccc c
    12 12 12 12 ... # c'
    9 9 9 9 ... # a
    5 5 5 5 ... # f
    4 4 4 4 ... # e 
    2 2 2 2 ... # d
    10 10 10 10 ... # BbBbBb Bb
    9 9 9 9 ... # a
    5 5 5 5 ... # f
    7 7 7 7 ... # g
    5 5 5 5 ... # f
    5 5 5 5 ... # ...
    ];
bdayonsets=[1 0 0 1 ...
    1 0 0 0 ...
    1 0 0 0 ...
    1 0 0 0 ...
    1 0 0 0 ...
    0 0 0 0 ...
    1 0 0 1 ...
    1 0 0 0 ...
    1 0 0 0 ...
    1 0 0 0 ...
    1 0 0 0 ...
    0 0 0 0 ...
    1 0 0 1 ...
    1 0 0 0 ...
    1 0 0 0 ...
    1 0 0 0 ...
    1 0 0 0 ...
    1 0 0 0 ...
    1 0 0 1 ...
    1 0 0 0 ...
    1 0 0 0 ...
    1 0 0 0 ...
    1 0 0 0 ...
    0 0 0 0 ...
    ];

clocknotes=[ ...
    7 7 7 5 ... # ggg f
    4 4 4 7 ... # eee g
    12 12 12 12 ... # c'
    12 12 12 12 ... # c'
    11 11 11 11 ... # h
    11 11 11 11 ... # h
    5 5 5 4 ... # fff e
    2 2 2 4 ... # ddd e
    5 5 5 5 ... # f
    5 5 5 5 ... # f
    4 4 4 4 ... # e 
    4 4 4 4 ... # ...
    7 7 7 5 ... # ggg f
    4 4 4 7 ... # eee g
    16 16 16 16 ... # e'
    12 12 12 12 ... # c'
    11 11 11 11 ... # h
    9 9 9 9 ... # a
    7 7 7 5 ... # ggg f
    4 4 4 7 ... # eee g
    12 12 12 12 ... # c'
    11 11 11 11 ... # h
    12 12 12 12 ... # c'
    12 12 12 12 ... # ...
    ];
clockonsets=[...
    1 0 0 1 ...
    1 0 0 1 ...
    1 0 0 0 ...
    1 0 0 0 ...
    1 0 0 0 ...
    0 0 0 0 ...
    1 0 0 1 ...
    1 0 0 1 ...
    1 0 0 0 ...
    1 0 0 0 ...
    1 0 0 0 ...
    0 0 0 0 ...
    1 0 0 1 ...
    1 0 0 1 ...
    1 0 0 0 ...
    1 0 0 0 ...
    1 0 0 0 ...
    1 0 0 0 ...
    1 0 0 1 ...
    1 0 0 1 ...
    1 0 0 0 ...
    1 0 0 0 ...
    1 0 0 0 ...
    0 0 0 0 ...
    ];

% appromixated from female/mid
seq_notes{1}=[0 2 0]; % c d c
seq_onsets{1}=[1 1 1];
seq_notes{2}=[-3 -5 0]; % A G c
seq_onsets{2}=[1 1 1];
seq_notes{3}=[-3 -5 2 0]; % A G d c
seq_onsets{3}=[1 1 1 1];
seq_notes{4}=[-5 -5 -5 -3 -3]; % G . G A..
seq_onsets{4}=[1 0 1 1 0];
seq_notes{5}=[4 4 0 0 -1 -1 -3 -3 5 5]; % e c B A . f . 
seq_onsets{5}=[1 0 1 0 1 0 1 0 1 0];
seq_notes{6}=[-4 -4 -5]; % Ab Ab G
seq_onsets{6}=[1 1 1];
seq_notes{7}=[-2 -2 -2 -4 -5 -5 -5 -5]; % Bb Ab G
seq_onsets{7}=[1 0 0 1 1 0 0 0];
seq_notes{8}=[-4 -4 -4 -5 -7 -7 -7 -5]; % Ab G F G
seq_onsets{8}=[1 0 0 1 1 0 0 1];
seq_notes{9}=[-4 -5 -5 -2 -2]; % Ab G Bb
seq_onsets{9}=[1 1 0 1 0];
seq_notes{10}=[0 0 0 0 -2 -2 -2 -4 -5 -5 -5 -5]; % c Bb Ab G
seq_onsets{10}=[1 0 0 0 1 0 0 1 1 0 0 0];


% init output variable
retval=struct();
retval.inputdir=inputdir;

behav_data=readtable([inputdir filesep 'data.csv']);
retval.behav_data=behav_data;

% parse selections (lang/gender/vocal range)
idx_lang=find(cellfun( @(x) ismember( behav_data.lang{1}, cellstr(x) ), lang_list ));
idx_pitch=find(cellfun( @(x) ismember( behav_data.vocal_range{1}, cellstr(x) ), pitch_list ));
idx_gender=find(cellfun( @(x) ismember( behav_data.voice_type{1}, cellstr(x) ), gender_list ));
% => now idx_lang & idx_gender should be in [1,2], idx_pitch in [1,2,3]

% cut novsong to parts with more exact limits (duration of novsong stimulus +-0.5s) and process them
if exist([inputdir filesep 'novsong.mp3'],"file") && annot_ok(annot_novsong{idx_lang,idx_gender,idx_pitch},'novsong')
    retval.novsong_data=cell(1,3);
    [x,fs]=audioread([inputdir filesep 'novsong.mp3']);
    % sample limits for cutting, check time in seconds by e.g. lim1/fs
    if fix_stimulus_bugs
        dur_cut=dur_novsong(idx_lang,idx_gender,idx_pitch);
    else
        dur_cut=dur_famsong(idx_lang,idx_gender,idx_pitch); % bug (A), kept by default
    end
    lim1=[round(fs*2.5)+1,round(fs*(2.5+dur_cut+1))+1];
    lim2=[round(fs*(2.5+dur_cut+1))+2,round(fs*(2.5+2*dur_cut+2))+2];
    lim3=[round(fs*(2.5+2*dur_cut+2))+3,round(fs*(2.5+3*dur_cut+3))+3];
    % store 3 repetitions as separate mp3s
    % A participant who stopped early leaves a recording shorter than three
    % repetitions; clamp so the cut errors out as a short clip rather than an
    % index-out-of-bounds.
    nsamp=size(x,1);
    lim1=min(max(lim1,1),nsamp); lim2=min(max(lim2,1),nsamp); lim3=min(max(lim3,1),nsamp);
    audiowrite([inputdir filesep 'novsong_rep1.mp3'],x(lim1(1):lim1(2)),fs);
    audiowrite([inputdir filesep 'novsong_rep2.mp3'],x(lim2(1):lim2(2)),fs);
    audiowrite([inputdir filesep 'novsong_rep3.mp3'],x(lim3(1):lim3(2)),fs);

    novsong_template=clocknotes(clockonsets==1); % different style of defining the template
    novsong_delay=0.5; % should be the same in all, but in practice might be larger

    annotation = annot_novsong{idx_lang,idx_gender,idx_pitch};
    model_first_MIDI_note = annotation(1);
    model_onsets_plus_last_offset = annotation(2:end);
    % generate name in style of PaljonOnneaVaan/Female/Mid
    model_name=[novsong_names{idx_lang} '/' gender_list{idx_gender} '/' pitch_list{idx_pitch}];
    % actual model data
    model_estimate = find_model_estimate(model, model_name);
    for rep=1:3
        tmp=cell(1,3);
        participant_recording_fname=[inputdir filesep 'novsong_rep' num2str(rep) '.mp3'];
        % process using three different delays
        model_first_MIDI_note = annotation(1);
        model_onsets_plus_last_offset = annotation(2:end);
        tmp{1}=safe_singing_accuracy(model_estimate,participant_recording_fname,novsong_template,model_onsets_plus_last_offset,model_first_MIDI_note,novsong_delay);

        model_first_MIDI_note = annotation(1)+annotation(2);
        model_onsets_plus_last_offset = annotation(3:end);
        tmp{2}=safe_singing_accuracy(model_estimate,participant_recording_fname,novsong_template(2:end),model_onsets_plus_last_offset,model_first_MIDI_note,novsong_delay);

        model_first_MIDI_note = annotation(1)+annotation(3);
        model_onsets_plus_last_offset = annotation(4:end);
        tmp{3}=safe_singing_accuracy(model_estimate,participant_recording_fname,novsong_template(3:end),model_onsets_plus_last_offset,model_first_MIDI_note,novsong_delay);

        % select best match
        min_idx=pick_best_delay(tmp); % [] when no delay hypothesis scored
        if isempty(min_idx)
            retval.novsong_best_delay(rep)=NaN;
            retval.novsong_data{rep}=[];
        else
            retval.novsong_best_delay(rep)=min_idx; % best delay
            retval.novsong_data{rep}=tmp{min_idx}; % store singingaccuracy data
        end
    end
else
    % input file not found
    disp('novsong.mp3 not found')
    % store empty values as placeholder
    retval.novsong_best_delay=[NaN NaN NaN];
    retval.novsong_data=cell(1,3);
end

if exist([inputdir filesep 'famsong_along.mp3'],"file") && annot_ok(annot_famsong{idx_lang,idx_gender,idx_pitch},'famsong_along')
    famsong_template=bdaynotes(bdayonsets==1); % different style of defining the template
    famsong_delay=3; % should be the same in all, but in practice might be larger

    annotation = annot_famsong{idx_lang,idx_gender,idx_pitch};
    model_first_MIDI_note = annotation(1);
    model_onsets_plus_last_offset = annotation(2:end);
    % generate name in style of PaljonOnneaVaan/Female/Mid
    model_name=[famsong_names{idx_lang} '/' gender_list{idx_gender} '/' pitch_list{idx_pitch}];
    % actual model data
    model_estimate = find_model_estimate(model, model_name);

    tmp=cell(1,3);
    participant_recording_fname=[inputdir filesep 'famsong_along.mp3'];
    % process using three different delays
    model_first_MIDI_note = annotation(1);
    model_onsets_plus_last_offset = annotation(2:end);
    tmp{1}=safe_singing_accuracy(model_estimate,participant_recording_fname,famsong_template,model_onsets_plus_last_offset,model_first_MIDI_note,famsong_delay);

    model_first_MIDI_note = annotation(1)+annotation(2);
    model_onsets_plus_last_offset = annotation(3:end);
    tmp{2}=safe_singing_accuracy(model_estimate,participant_recording_fname,famsong_template(2:end),model_onsets_plus_last_offset,model_first_MIDI_note,famsong_delay);

    model_first_MIDI_note = annotation(1)+annotation(3);
    model_onsets_plus_last_offset = annotation(4:end);
    tmp{3}=safe_singing_accuracy(model_estimate,participant_recording_fname,famsong_template(3:end),model_onsets_plus_last_offset,model_first_MIDI_note,famsong_delay);

    % select best match
    min_idx=pick_best_delay(tmp); % [] when no delay hypothesis scored
    if isempty(min_idx)
        retval.famsong_along_best_delay=NaN;
        retval.famsong_along_data=[];
    else
        retval.famsong_along_best_delay=min_idx; % best delay
        retval.famsong_along_data=tmp{min_idx}; % store singingaccuracy data
    end

else
    % input file not found
    disp('famsong_along.mp3 not found')
    % store empty values as placeholder
    retval.famsong_along_best_delay=NaN;
    retval.famsong_along_data=[];    
end

if exist([inputdir filesep 'famsong_memory.mp3'],"file") && annot_ok(annot_famsong{idx_lang,idx_gender,idx_pitch},'famsong_memory')
    famsong_template=bdaynotes(bdayonsets==1); % different style of defining the template
    famsong_memory_delay=0; % in theory could start from the beginning

    annotation = annot_famsong{idx_lang,idx_gender,idx_pitch};
    model_first_MIDI_note = annotation(1);
    model_onsets_plus_last_offset = annotation(2:end);
    % generate name in style of PaljonOnneaVaan/Female/Mid
    model_name=[famsong_names{idx_lang} '/' gender_list{idx_gender} '/' pitch_list{idx_pitch}];
    % actual model data
    model_estimate = find_model_estimate(model, model_name);

    tmp=cell(1,3);
    participant_recording_fname=[inputdir filesep 'famsong_memory.mp3'];
    % process using three different delays
    model_first_MIDI_note = annotation(1);
    model_onsets_plus_last_offset = annotation(2:end);
    tmp{1}=safe_singing_accuracy(model_estimate,participant_recording_fname,famsong_template,model_onsets_plus_last_offset,model_first_MIDI_note,famsong_memory_delay);

    model_first_MIDI_note = annotation(1)+annotation(2);
    model_onsets_plus_last_offset = annotation(3:end);
    tmp{2}=safe_singing_accuracy(model_estimate,participant_recording_fname,famsong_template(2:end),model_onsets_plus_last_offset,model_first_MIDI_note,famsong_memory_delay);

    model_first_MIDI_note = annotation(1)+annotation(3);
    model_onsets_plus_last_offset = annotation(4:end);
    tmp{3}=safe_singing_accuracy(model_estimate,participant_recording_fname,famsong_template(3:end),model_onsets_plus_last_offset,model_first_MIDI_note,famsong_memory_delay);

    % select best match
    min_idx=pick_best_delay(tmp); % [] when no delay hypothesis scored
    if isempty(min_idx)
        retval.famsong_memory_best_delay=NaN;
        retval.famsong_memory_data=[];
    else
        retval.famsong_memory_best_delay=min_idx; % best delay
        retval.famsong_memory_data=tmp{min_idx}; % store singingaccuracy data
    end

else
    % input file not found
    disp('famsong_memory.mp3 not found')
    % store empty values as placeholder
    retval.famsong_memory_best_delay=NaN;
    retval.famsong_memory_data=[];    
end

% then tone sequences and single tones

for seq=1:10
    if exist([inputdir filesep 'toneseq' num2str(seq) '.mp3'],"file") && annot_ok(annot_toneseq{idx_gender,idx_pitch,seq},['toneseq' num2str(seq)])
        seq_template=seq_notes{seq}(seq_onsets{seq}==1); % different style of defining the template
        if fix_stimulus_bugs
            seq_delay=dur_toneseq(idx_gender,idx_pitch,seq)+1;
        else
            seq_delay=dur_toneseq(idx_gender,idx_pitch)+1; % bug (B), kept by default
        end
    
        annotation = annot_toneseq{idx_gender,idx_pitch,seq};
        model_first_MIDI_note = annotation(1);
        model_onsets_plus_last_offset = annotation(2:end);
        % generate name in style of PaljonOnneaVaan/Female/Mid
        model_name=['ToneSequences/' gender_list{idx_gender} '/' pitch_list{idx_pitch} '_' num2str(seq)];
        % actual model data
        model_estimate = find_model_estimate(model, model_name);

        participant_recording_fname=[inputdir filesep 'toneseq' num2str(seq) '.mp3'];
        retval.toneseq_data{seq}=safe_singing_accuracy(model_estimate,participant_recording_fname,seq_template,model_onsets_plus_last_offset,model_first_MIDI_note,seq_delay);    
    else
        % input file not found
        disp(['toneseq' num2str(seq) '.mp3 not found'])
        % store empty values as placeholder
        retval.toneseq_data{seq}=[];
    end
    if exist([inputdir filesep 'toneseqrep' num2str(seq) '.mp3'],"file") && annot_ok(annot_toneseq{idx_gender,idx_pitch,seq},['toneseqrep' num2str(seq)])
        seq_template=seq_notes{seq}(seq_onsets{seq}==1); % different style of defining the template
        if fix_stimulus_bugs
            seq_delay=dur_toneseq(idx_gender,idx_pitch,seq)+1;
        else
            seq_delay=dur_toneseq(idx_gender,idx_pitch)+1; % bug (B), kept by default
        end
    
        annotation = annot_toneseq{idx_gender,idx_pitch,seq};
        model_first_MIDI_note = annotation(1);
        model_onsets_plus_last_offset = annotation(2:end);
        % generate name in style of PaljonOnneaVaan/Female/Mid
        model_name=['ToneSequences/' gender_list{idx_gender} '/' pitch_list{idx_pitch} '_' num2str(seq)];
        % actual model data
        model_estimate = find_model_estimate(model, model_name);

        participant_recording_fname=[inputdir filesep 'toneseqrep' num2str(seq) '.mp3'];
        retval.toneseqrep_data{seq}=safe_singing_accuracy(model_estimate,participant_recording_fname,seq_template,model_onsets_plus_last_offset,model_first_MIDI_note,seq_delay);    
    else
        % input file not found
        disp(['toneseq' num2str(seq) '.mp3 not found'])
        % store empty values as placeholder
        retval.toneseqrep_data{seq}=[];
    end
end

for tone=1:8
    if exist([inputdir filesep 'tone' num2str(tone) '.mp3'],"file") && annot_ok(annot_singletone{idx_gender,idx_pitch,tone},['tone' num2str(tone)])
        tone_template=0; % simple case
        tone_delay=dur_singletone(idx_gender,idx_pitch)+1; % should be identical for all
    
        annotation = annot_singletone{idx_gender,idx_pitch,tone};
        model_first_MIDI_note = annotation(1);
        model_onsets_plus_last_offset = annotation(2:end);
        % generate name in style of PaljonOnneaVaan/Female/Mid
        model_name=['SingleTones/' gender_list{idx_gender} '/' pitch_list{idx_pitch} '_' num2str(tone)];
        % actual model data
        model_estimate = find_model_estimate(model, model_name);

        participant_recording_fname=[inputdir filesep 'tone' num2str(tone) '.mp3'];
        retval.tone_data{tone}=safe_singing_accuracy(model_estimate,participant_recording_fname,tone_template,model_onsets_plus_last_offset,model_first_MIDI_note,tone_delay);    
    else
        % input file not found
        disp(['tone' num2str(tone) '.mp3 not found'])
        % store empty values as placeholder
        retval.tone_data{tone}=[];
    end
    if exist([inputdir filesep 'tonerep' num2str(tone) '.mp3'],"file") && annot_ok(annot_singletone{idx_gender,idx_pitch,tone},['tonerep' num2str(tone)])
        tone_template=0; % simple case
        tone_delay=dur_singletone(idx_gender,idx_pitch)+1; % should be identical for all
    
        annotation = annot_singletone{idx_gender,idx_pitch,tone};
        model_first_MIDI_note = annotation(1);
        model_onsets_plus_last_offset = annotation(2:end);
        % generate name in style of PaljonOnneaVaan/Female/Mid
        model_name=['SingleTones/' gender_list{idx_gender} '/' pitch_list{idx_pitch} '_' num2str(tone)];
        % actual model data
        model_estimate = find_model_estimate(model, model_name);

        participant_recording_fname=[inputdir filesep 'tonerep' num2str(tone) '.mp3'];
        retval.tonerep_data{tone}=safe_singing_accuracy(model_estimate,participant_recording_fname,tone_template,model_onsets_plus_last_offset,model_first_MIDI_note,tone_delay);    
    else
        % input file not found
        disp(['tonerep' num2str(tone) '.mp3 not found'])
        % store empty values as placeholder
        retval.tonerep_data{tone}=[];
    end
end