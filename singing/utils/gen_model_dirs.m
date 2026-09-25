% generate "perfect" data directories (2*2*3=12) for reference
% e.g. 'modeldir_en_female_high','modeldir_en_female_low',...,'modeldir_fi_male_mid'
% 
% 2025-12-17 initial version

load all_dur % dur_* contain stim durations; 
             % order idx_lang,idx_gender,idx_pitch (2x2x3 for songs) 
             % or simpler idx_gender,idx_pitch,stim_number 
             % (2x2xN for singletone/toneseq)
load all_annot % annot_* contains annotations, first value MIDI note, then 
               % manually marked note onsets in seconds
               % same order as in all_dur

gender_list={'Male','Female'};
pitch_list={'Low','Mid','High'};
pitch_list2={'Low','Mid','Hi'}; % for some reason en/male had this naming pattern as well 
lang_list={'en','fi'};

novsong_names={'TimeItIs','KelloLaulu'};
famsong_names={'HappyBirthday','PaljonOnneaVaan'};

for ll=1:numel(lang_list)
    for gg=1:numel(gender_list)
        for pp=1:numel(pitch_list)
            dirname=['modeldir_' lower(lang_list{ll}) '_' lower(gender_list{gg}) '_' lower(pitch_list{pp})];
            mkdir(dirname);
            fprintf('generating %s..\n',dirname);

            % start with data.csv
            f=fopen([dirname filesep 'data.csv'],'w');
            fprintf(f,",voice_type,vocal_range,lang,studyID,userID,timeEnd,is_helping,duration_s,rating\n");
            fprintf(f,"famsong_along,%s,%s,%s,,,,,,\n",gender_list{gg},pitch_list{pp},lang_list{ll});
            fclose(f);

            % then with novsong
            if exist(['singing' filesep novsong_names{ll} filesep gender_list{gg} filesep pitch_list{pp} '.mp3'])
                [x,fs]=audioread(['singing' filesep novsong_names{ll} filesep gender_list{gg} filesep pitch_list{pp} '.mp3']);
            elseif exist(['singing' filesep novsong_names{ll} filesep gender_list{gg} filesep pitch_list2{pp} '.mp3'])
                [x,fs]=audioread(['singing' filesep novsong_names{ll} filesep gender_list{gg} filesep pitch_list2{pp} '.mp3']);
            else
                error(['singing' filesep novsong_names{ll} filesep gender_list{gg} filesep pitch_list{pp} '.mp3 not found']);
            end

            audiobuffer=zeros(60*fs,1);
            audiobuffer(3*fs:3*fs+size(x,1)-1)=x(:,1); % only take left chan, start with 3s offset
            % + repetitions with 1s break in between
            audiobuffer(4*fs+round(fs*(dur_novsong(ll,gg,pp))):4*fs+round(fs*(dur_novsong(ll,gg,pp)))+size(x,1)-1)=x(:,1); % only take left chan
            audiobuffer(5*fs+2*round(fs*(dur_novsong(ll,gg,pp))):5*fs+2*round(fs*(dur_novsong(ll,gg,pp)))+size(x,1)-1)=x(:,1); % only take left chan

            audiowrite([dirname filesep 'novsong.mp3'],audiobuffer,fs);

            % continue with famsong + famsong_along
            if exist(['singing' filesep famsong_names{ll} filesep gender_list{gg} filesep pitch_list{pp} '.mp3'])
                [x,fs]=audioread(['singing' filesep famsong_names{ll} filesep gender_list{gg} filesep pitch_list{pp} '.mp3']);
            elseif exist(['singing' filesep famsong_names{ll} filesep gender_list{gg} filesep pitch_list2{pp} '.mp3'])
                [x,fs]=audioread(['singing' filesep famsong_names{ll} filesep gender_list{gg} filesep pitch_list2{pp} '.mp3']);
            else
                error(['singing' filesep famsong_names{ll} filesep gender_list{gg} filesep pitch_list{pp} '.mp3 not found']);
            end

            audiobuffer=zeros(30*fs,1);
            audiobuffer(3*fs:3*fs+size(x,1)-1)=x(:,1); % only take left chan, start with 3s offset

            audiowrite([dirname filesep 'famsong_memory.mp3'],audiobuffer,fs);            
            audiowrite([dirname filesep 'famsong_along.mp3'],audiobuffer,fs);         

            % then with toneseq
            for tt=1:10,
                if exist(['singing' filesep 'ToneSequences' filesep gender_list{gg} filesep pitch_list{pp} '_' num2str(tt) '.mp3'])
                    [x,fs]=audioread(['singing' filesep 'ToneSequences' filesep gender_list{gg} filesep pitch_list{pp} '_' num2str(tt) '.mp3']);
                else
                    error(['singing' filesep 'ToneSequences' filesep gender_list{gg} filesep pitch_list{pp} '_' num2str(tt) '.mp3 not found']);
                end
                audiobuffer=zeros(15*fs,1);
                audiobuffer(round(fs*(dur_toneseq(gg,pp,tt)+1)):round(fs*(dur_toneseq(gg,pp,tt)+1))+size(x,1)-1)=x(:,1); % only take left chan, start with duration + 1s offset
    
                audiowrite([dirname filesep 'toneseq' num2str(tt) '.mp3'],audiobuffer,fs);            
                audiowrite([dirname filesep 'toneseqrep' num2str(tt) '.mp3'],audiobuffer,fs);         
            end
            % ..and single tones
            for tt=1:8,
                if exist(['singing' filesep 'SingleTones' filesep gender_list{gg} filesep pitch_list{pp} '_' num2str(tt) '.mp3'])
                    [x,fs]=audioread(['singing' filesep 'SingleTones' filesep gender_list{gg} filesep pitch_list{pp} '_' num2str(tt) '.mp3']);
                else
                    error(['singing' filesep 'SingleTones' filesep gender_list{gg} filesep pitch_list{pp} '_' num2str(tt) '.mp3 not found']);
                end
                audiobuffer=zeros(7*fs,1);
                audiobuffer(round(fs*(dur_singletone(gg,pp,tt)+1)):round(fs*(dur_singletone(gg,pp,tt)+1))+size(x,1)-1)=x(:,1); % only take left chan, start with duration + 1s offset
    
                audiowrite([dirname filesep 'tone' num2str(tt) '.mp3'],audiobuffer,fs);            
                audiowrite([dirname filesep 'tonerep' num2str(tt) '.mp3'],audiobuffer,fs);         
            end
        end
    end
end