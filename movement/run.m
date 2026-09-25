addpath('/Users/pdealcan/Documents/code/mmbb/processing/processing_pipeline/feature_extraction/movement/utils/')

warnID = 'MATLAB:table:ModifiedAndSavedVarnames';
warning('off', warnID);

folder = '/Users/pdealcan/Documents/data/processed/movement_sliced/';
files = dir(fullfile(folder, '*.csv'));
allData = table();

% Suppose you have a cell array of tables
dataList = {};  % empty list initially

% Preallocate a cell array to hold each iteration's table
allData = cell(1, length(files));

% Loop through each file
for k = 1:length(files)
    filename = fullfile(folder, files(k).name);
    
    % Read the CSV into a table
    df = readtable(filename);

    % Column names
     
    expectedNames = ["Unnamed_0", "studyID", "userID", "startDateJATOS", "endDateJATOS", "trial_index", "stimulus", "x", "y", "z", "t", "timeAudio", "gamma", "alpha", "beta"];

    if height(df) > 5 %Only take dfs with more than 5 accelerometer observations

        % Unique values from column "stimulus"
        stimName = erase(unique(df.stimulus), '.wav');
    
        % Unique values from column "userID"
        userID = unique(df.userID);

        % Unique values from column "studyID"
        studyID = unique(df.studyID);

        % Unique values from column "startDateJATOS"
        startDateJATOS = unique(df.startDateJATOS);
        
        % All values from column "rt"
        accel = df(:, {'t','x','y','z'});
        accel = accel{:,:};
        accel = accel(~any(isnan(accel(:, 2:4)), 2), :); %Remove NaNs (rare)
        if ~any(all(isnan(accel), 1)) %Remove data with only NaNs
            if contains(stimName{1}, 'silence')
                joe = MovementClass(userID, stimName, accel);
                bpms = nan;
            else
                % Read the table
                bpms = '/Users/pdealcan/Documents/code/mmbb/processing/beat_annotation/bpms';
                bpms = fullfile(bpms, strcat(stimName{1}, ".txt"));
                bpms = readtable(bpms);
                bpms = bpms.TIME;
                
                tempoChanges = "/Users/pdealcan/Documents/code/mmbb/processing/beat_annotation/tempoChanges/";
                tempoChanges = fullfile(tempoChanges, strcat(stimName{1}, ".txt"));
                tempoChanges = readtable(tempoChanges);
                tempoChanges = tempoChanges.TIME*1000;
                
                beatTimes = "/Users/pdealcan/Documents/code/mmbb/processing/beat_annotation/beat_times/";
                beatTimes = fullfile(beatTimes, strcat(stimName{1}, ".txt"));
                beatTimes = readtable(beatTimes);
                beatTimes = beatTimes.TIME*1000;
        
                %%Movement objects have the following properties
                joe = MovementClass(userID, stimName, accel, tempoChanges, bpms, beatTimes);
            end

            % Call all your methods
            rms             = joe.runRMS();
            strength        = joe.getStrength();
            periodVal       = joe.period();
            ed              = joe.runED();
            userID          = joe.userID;
            stimulus        = joe.stimulus;

            %if not self paced:
            if contains(stimName{1}, 'silence')
                phaseConsistency = [NaN, NaN, NaN];
                proportion = [NaN, NaN, NaN];
                originalbpm_1 = NaN;
                originalbpm_2 = NaN;
                originalbpm_3 = NaN;   
            else
                phaseConsistency= joe.runPhaseConsistency();
                proportion      = joe.runProportion();
                bpms = num2cell(bpms');
                originalbpm_1 = bpms{1};
                originalbpm_2 = bpms{2};
                originalbpm_3 = bpms{3};   
            end

   
            % Create a table for this iteration
            T = table(rms, strength, periodVal, ed, phaseConsistency, proportion, userID, studyID, stimulus, startDateJATOS, originalbpm_1, originalbpm_2, originalbpm_3);

            % Store it in the cell array
            allData{k} = T;
            disp(userID)

        else
            %Do nothing. Data empty
        end
    end
end

%allData = allData(~cellfun(@isempty, allData));
%movement_features = vertcat(allData{:});


outputFolder = '/Users/pdealcan/Documents/code/mmbb/analyses/movement/utils/temp/';
if ~exist(outputFolder, 'dir')
    mkdir(outputFolder);
end

for i = 1:numel(allData)
    if ~isempty(allData{i})
        filename = fullfile(outputFolder, sprintf('table_%04d.csv', i));
        writetable(allData{i}, filename);
    end
end
%writetable(movement_features, '/Users/pdealcan/Documents/data/processed/final_movement_features/movement_features.csv');

