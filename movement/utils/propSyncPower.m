function final_props = propSyncPower(pca_accel, bpm)
	sr = 100; % Sampling frequency in Hz (adjust as needed)

	% Step 1: Fourier Transform
	fftResult = fft(pca_accel(:,2));

	% Step 2: Absolute Value and Square (Power Spectrum)
	powerSpectrum = abs(fftResult).^2;

	% Step 3: Compute frequency values
	n = length(pca_accel(:,2));             % Number of samples
	frequencies = (0:n-1) * (sr / n);       % Sampling rate in Hz

	% Optional: Only keep the first half of frequencies for real-valued signals
	halfIdx = 1:ceil(n/2);                  % Positive frequencies
	frequencies = frequencies(halfIdx);
	powerSpectrum = powerSpectrum(halfIdx);

	% Convert frequencies to BPM (multiply by 60)
	frequenciesBPM = frequencies * 60;

	% Concatenate without changing the values
	total_power = sum(powerSpectrum(:));
	props = [frequenciesBPM(:), powerSpectrum(:)];

	% Calculate powrer on each metric level
	metricLevels = [bpm/2, bpm, bpm*2];
	final_props = zeros(1, length(metricLevels)); % pre-allocate

	for i = 1:length(metricLevels)
	    X = metricLevels(i);
	    
	    % Calculate ±5% BPM range
	    lowerBound = X - 0.05 * X;
	    upperBound = X + 0.05 * X;
	    
	    % Filter rows where first column is within bounds
	    filteredMatrix = props(props(:,1) >= lowerBound & props(:,1) <= upperBound, :);
	    
	    % Sum the second column of filtered rows
	    final_props(i) = sum(filteredMatrix(:,2))/total_power;
	end
end
