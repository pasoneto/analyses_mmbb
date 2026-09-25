% read all (manual) annotations of singing battery songs from Annotation/*/*/*.txt
%
% 2025-12-16 unified variable names
% ?? initial version

gender_list={'Male','Female'};
pitch_list={'Low','Mid','High'};
%lang_list={'en','fi'}; % not used here, but as a reminder

%% single tones
annot_base='SingleTones';
n_samples=8;
annot_singletone=cell(numel(gender_list),numel(pitch_list),n_samples);

for g=1:2
    gend_now=gender_list{g};
    for p=1:3
        pitch_now=pitch_list{p};
        for n=1:n_samples
            tmp=importdata(['Annotations' filesep annot_base filesep gend_now filesep pitch_now '_' num2str(n) ' ' gend_now '.txt']);
            annot_singletone{g,p,n}=tmp;
        end
    end
end

%% tone sequences
annot_base='ToneSequences';
n_samples=10;
annot_toneseq=cell(numel(gender_list),numel(pitch_list),n_samples);

for g=1:2
    gend_now=gender_list{g};
    for p=1:3
        pitch_now=pitch_list{p};
        for n=1:n_samples
            tmp=importdata(['Annotations' filesep annot_base filesep gend_now filesep annot_base ' ' gend_now ' ' pitch_now '_' num2str(n) '.txt']);
            annot_toneseq{g,p,n}=tmp;
        end
    end
end

%% happy birthday / en
annot_base='HappyBirthday';
%annot_bday_en=cell(numel(gender_list),numel(pitch_list));
annot_famsong=cell(2,numel(gender_list),numel(pitch_list));

for g=1:2
    gend_now=gender_list{g};
    for p=1:3
        pitch_now=pitch_list{p};
            tmp=importdata(['Annotations' filesep annot_base filesep gend_now filesep 'Happy Birthday ' gend_now ' ' pitch_now '.txt']);
            %annot_bday_en{g,p}=tmp;
            annot_famsong{1,g,p}=tmp;
    end
end

%% happy birthday / fi
annot_base='PaljonOnneaVaan';
annot_bday_fi=cell(numel(gender_list),numel(pitch_list));

for g=1:2
    gend_now=gender_list{g};
    for p=1:3
        pitch_now=pitch_list{p};
            tmp=importdata(['Annotations' filesep annot_base filesep gend_now filesep annot_base ' ' gend_now ' ' pitch_now '.txt']);
            %annot_bday_fi{g,p}=tmp;
            annot_famsong{2,g,p}=tmp;
    end
end

%% clock song / en
annot_base='TimeItIs';
annot_clock_en=cell(numel(gender_list),numel(pitch_list));
annot_novsong=cell(2,numel(gender_list),numel(pitch_list));

for g=1:2
    gend_now=gender_list{g};
    for p=1:3
        pitch_now=pitch_list{p};
            tmp=importdata(['Annotations' filesep annot_base filesep gend_now filesep annot_base ' ' gend_now ' ' pitch_now '.txt']);
            %annot_clock_en{g,p}=tmp;
            annot_novsong{1,g,p}=tmp;
    end
end

%% clock song / fi
annot_base='KelloLaulu';
annot_clock_fi=cell(numel(gender_list),numel(pitch_list));

for g=1:2
    gend_now=gender_list{g};
    for p=1:3
        pitch_now=pitch_list{p};
            tmp=importdata(['Annotations' filesep annot_base filesep gend_now filesep annot_base ' ' gend_now ' ' pitch_now '.txt']);
            %annot_clock_fi{g,p}=tmp;
            annot_novsong{2,g,p}=tmp;
    end
end

%save('all_annot.mat','annot_singletone','annot_toneseq','annot_bday_en','annot_bday_fi','annot_clock_en','annot_clock_fi','annot_novsong','annot_famsong')
save('all_annot.mat','annot_singletone','annot_toneseq','annot_novsong','annot_famsong')
