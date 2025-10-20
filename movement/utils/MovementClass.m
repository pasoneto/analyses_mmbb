classdef MovementClass
    properties
        userID
        stimulus
        accel
        tempoChanges
        bpms
        beatTimes
	pca1st
	accelUpsampled
	sr
    end
    
    methods
        function obj = MovementClass(userID, stimulus, accel, tempoChanges, bpms, beatTimes)
            obj.userID       = userID;
            obj.stimulus     = stimulus;
            obj.accel        = accel;

            if nargin == 6
              if length(tempoChanges)+1 ~= length(bpms) %number of tempo changes needs to be equal to number of BPMs + 1
                error('Number of tempo changes and bpms dont match!');
              end

              obj.tempoChanges = tempoChanges;
              obj.bpms = bpms;
              obj.beatTimes = beatTimes;
              
            else
              obj.tempoChanges = [];
              obj.bpms = [];
              obj.beatTimes = [];
            end

            % Run PCA and upsample automatically upon initialization
            obj.accelUpsampled = obj.runUpsample();
            obj.pca1st = obj.runPCA(); %Run PCA after upsampling
	    obj.sr = 100; %Default sampling rate after upsampling

            %If tempo changes and bpms are provided, trial is either metronome or song,
            %so accel and beat times should be segmented
            if nargin == 6
              obj.accel = divideAccelByTempoChanges(obj.accel, tempoChanges);
              obj.pca1st = divideAccelByTempoChanges(obj.pca1st, tempoChanges);
              obj.beatTimes = divideAccelByTempoChanges(beatTimes, tempoChanges);
              obj.accelUpsampled = divideAccelByTempoChanges(obj.accelUpsampled, tempoChanges);
	    end

        end
	
	%%Functions to run automatically upon object initialization
	%PCA
	function pcaOut = runPCA(obj)
	    if iscell(obj.accel)
		pcaOut = cellfun(@(x) computeFirstPCA(x), obj.accelUpsampled, 'UniformOutput', false);
	    else
		pcaOut = computeFirstPCA(obj.accelUpsampled);
	    end
	end

	%Upsampling
	function upsampled = runUpsample(obj)
	    if iscell(obj.accel)
		upsampled = cellfun(@(x) upsample(x), obj.accel, 'UniformOutput', false);
	    else
		upsampled = upsample(obj.accel);
	    end
	end

	%RMS
	function rmsOut = runRMS(obj)
	    if iscell(obj.accelUpsampled)
		rmsOut = cellfun(@(x) rms(x), obj.accelUpsampled, 'UniformOutput', false);
	    else
		rmsOut = [rms(obj.accelUpsampled), NaN, NaN];
	    end
	end

	%Tempo estimation
	function bpmOut = period(obj)
	    if iscell(obj.pca1st)
		bpmOut = cellfun(@(x) estimateTempo(x), obj.pca1st, 'UniformOutput', false);
	    else
		bpmOut = [estimateTempo(obj.pca1st), NaN, NaN];
	    end
	end

	%Periodicity strength
	function perStrength = getStrength(obj)
	    if iscell(obj.pca1st)
		perStrength = cellfun(@(x) periodicityStrength(x), obj.pca1st, 'UniformOutput', false);
	    else
		perStrength = [periodicityStrength(obj.pca1st), NaN, NaN]; 
	    end
	end

	%Proportion synchronized power
	function result_prop = runProportion(obj)
	    if iscell(obj.pca1st)
		result_prop = cellfun(@(x, y) propSyncPower(x, y), ...
                      		obj.pca1st, num2cell(obj.bpms(:))', ...
                      		'UniformOutput', false);
	    else
		result_prop = [NaN, NaN, Nan];
	    end
	end

	%Effective dimensionality
	function result_ED = runED(obj)
	    if iscell(obj.accelUpsampled)
		result_ED = cellfun(@(x) effectiveDimensionality(x), ...
                      		obj.accelUpsampled, ...
                      		'UniformOutput', false);
	    else
		result_ED = [effectiveDimensionality(obj.accelUpsampled), NaN, NaN];
	    end
	end

	%Phase consistency
	function result_vl = runPhaseConsistency(obj)
	    if iscell(obj.accelUpsampled)
		result_vl = cellfun(@(x, y, z) vectorLength(x, y, z), ...
                      		obj.pca1st, ...
				obj.beatTimes, ...
				num2cell(obj.bpms(:))', ...
                      		'UniformOutput', false);
	    else
		result_vl = [NaN, NaN, NaN];
	    end
	end
    end
end
