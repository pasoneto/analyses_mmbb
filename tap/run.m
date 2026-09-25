addpath('/Users/pdealcan/Documents/code/mmbb/processing/processing_pipeline/feature_extraction/tap/utils/')

folder = '/Users/pdealcan/Documents/data/processed/tap_sliced/'
files = dir(fullfile(folder, '*.csv'));
allData = table();

% Suppose you have a cell array of tables
dataList = {};  % empty list initially

% Loop through each file
for k = 1:length(files)
    filename = fullfile(folder, files(k).name);
    
    % Read the CSV into a table
    df = readtable(filename);
    if height(df) > 10
	    % Unique values from column "stimulus"
	    stimName = unique(df.stimulus);
	   
	    % Unique values from studyID
	    studyID = unique(df.studyID);
	    
	    % Unique values from column "userID"
	    userID = unique(df.userID);

	    % Unique values from column "startDateJATOS"
	    startDateJATOS = unique(df.startDateJATOS);
	    
	    % All values from column "rt"
	    taps = df.rt;   % converts seconds to miliseconds
	    
	    if strcmp(stimName{1}, 'silence')
		%%Tap objects have the following properties
		joe = TapClass("joe", stimName, taps, taps);
		bpms = nan;
	    else
		% Read the table
		bpms = '/Users/pdealcan/Documents/code/mmbb/processing/beat_annotation/bpms/';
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
		
		%%Tap objects have the following properties
		joe = TapClass("joe", stimName, taps, taps, tempoChanges, bpms, beatTimes);
	    end
	    
	    %%Create object
	    removeFirstN = true;
	    n = 3;
	    
	    %%Compute features
	    itic = joe.iti(removeFirstN, n);
	    varc = joe.variability(removeFirstN, n);
	    driftc = joe.drift(removeFirstN, n);
	    
	    if strcmp(stimName{1}, 'silence')
		ordc = nan;
		angc = nan;
		metric_levelc = nan;
		bpmc = nan;
		confidencec = nan;
	    else
		[ordc, angc] = joe.kuramoto(removeFirstN, n);
		[metric_levelc, bpmc, confidencec] = joe.findMetricLevel(removeFirstN, n); %Finds the closest metric level to participant's median ITI
	    end
	    
	    segment = [1 2 3];
	    
	    if strcmp(stimName{1}, 'silence')
		segment = 1;
		% Create table
		T = table(...
		    itic', varc', driftc', ordc, angc, metric_levelc, bpmc, confidencec, bpms,...
		    repmat(string(stimName(:)), 1, 1), ...
		    repmat(string(userID(:)), 1, 1), ...
		    repmat(string(studyID(:)), 1, 1), ...
		    repmat(string(startDateJATOS(:)), 1, 1), ...
		    segment', ...
		    'VariableNames', {'itic','varc','driftc','ordc','angc','metric_levelc','bpmc','confidencec','bpm','stimName','userID', 'studyID', 'startDate', 'segment'});
	    else
		% Create table
		T = table(...
		    itic', varc', driftc', cell2mat(ordc), cell2mat(angc), string(metric_levelc), cell2mat(bpmc), cell2mat(confidencec), bpms,...
		    repmat(string(stimName(:)), 3, 1), ...
		    repmat(string(userID(:)), 3, 1), ...
		    repmat(string(studyID(:)), 3, 1), ...
		    repmat(string(startDateJATOS(:)), 3, 1), ...
		    segment', ...
		    'VariableNames', {'itic','varc','driftc','ordc','angc','metric_levelc','bpmc','confidencec','bpm','stimName','userID', 'studyID', 'startDate', 'segment'});
	    end

	    % Append this table to the list
	    dataList{end+1} = T;

	    %Checking bpms
	    %a = joe.iti()
	    %60/a(1)
	    %60/a(2)
	    %60/a(3)
    end
end

dataList = vertcat(dataList{:});
writetable(dataList, '/Users/pdealcan/Documents/data/processed/stage2/tap_metrics.csv')

