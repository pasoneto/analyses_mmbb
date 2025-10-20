function final_syncs = phaseConsistency(pca_accel, beatTimes, bpm)
   % pca_accel   -> Nx1 vector, first principal component of acceleration
   % bpm         -> beats per minute of the stimulus
   % sr          -> sampling rate of pc1 (Hz)
   % beatTimes   -> vector of beat times in ms
   if size(pca_accel,1) >= 1000 %At least 10 seconds in SR of 100
	%% 1. Bandpass filter around the tempo ±20%
	sr = 100;
	f0 = bpm / 60;                 % convert bpm to Hz
	bw = 0.2 * f0;                 % 20% bandwidth
	fLow = f0 - bw;
	fHigh = f0 + bw;

	%% 2. Separate acceleration 1st PCA and time
	time = pca_accel(:,1);
	pca_accel = pca_accel(:,2);

	%% 3. Design a Butterworth bandpass filter
	[b,a] = butter(2, [fLow fHigh]/(sr/2), 'bandpass');
	pc1Filtered = filtfilt(b, a, pca_accel);

	%% 4. Hilbert transform to get instantaneous phase
	analyticSignal = hilbert(pc1Filtered);
	instPhase = angle(analyticSignal);  % phase in radians

	%% 5. Get time and phase into same matrix
	time_and_phase = [time instPhase];

	%% 6. Create beat times for half and double metric levels
	%Down sample to slow time
	half_metric = beatTimes(1:2:end);

	%Interpolate to get double frequency
	double_indices = 1:0.5:length(beatTimes);
	original_indices = 1:length(beatTimes);
	double_metric = interp1(original_indices, beatTimes, double_indices, 'linear');

	%Merge all metric levels
	metric_levels = {half_metric, beatTimes, double_metric};
	final_syncs = zeros(1, length(metric_levels)); % pre-allocate size of phase consistencies

	%% 6. For each metric level, calculate instantaneous phase at beat time
	for l = 1:length(metric_levels)
	   current_beat_times = metric_levels{l};
	   selectedRows = zeros(length(current_beat_times), size(time_and_phase,2));
	   for i = 1:length(current_beat_times)
		% Compute absolute differences with column 1
		[~, idx] = min(abs(time_and_phase(:,1) - current_beat_times(i)));
		selectedRows(i,:) = time_and_phase(idx,:); % Select that row
	   end
	   phaseAtBeats = selectedRows(:, 2);

	   %Calculate Phase consistency
	   phconsist = abs(mean(exp(1i * phaseAtBeats)));  % ranges from 0 to 1

	   final_syncs(l) = phconsist;
	end
   else
	final_syncs = NaN;
   end
end
