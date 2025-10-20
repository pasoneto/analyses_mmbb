function bpm = estimateTempo(pca_accel)
% estimateTempo  Estimates tempo (in BPM) from the first principal component of acceleration
%
%   bpm = estimateTempo(pca_accel, fs, time)
%
%   Inputs:
%       pca_accel - first principal component (time and pca)
%
%   Output:
%       bpm       - estimated tempo in beats per minute (BPM)
%
%   Notes:
%       - Skips lags corresponding to > 300 BPM (period < 200 ms)
%       - Uses autocorrelation to find first significant lag
%       - Assumes `time` is in milliseconds
    
    %Sampling rate fixed. Change here if needed
    if isempty(pca_accel) %Segment came empty. Probably issue with accelerometer
	bpm = NaN;
    else
	sr = 100;
	time = pca_accel(:,1) - min(pca_accel(:,1));

	% Autocorrelation
	[acf, lags] = xcorr(pca_accel(:,2));
	midPoint = ceil(length(acf) / 2);   % index of zero lag
	acf = acf(midPoint:end);            % keep only positive lags
	lags = lags(midPoint:end);

	% Skip unrealistically small periods (200ms/300BPM)
	n_samples_skip = ceil((200 * sr) / 1000);

	% Find first significant lag (ignoring small periods)
	[~, firstLagIndex] = max(acf(n_samples_skip+1:end));
	firstLagIndex = firstLagIndex + n_samples_skip;

	% Convert lag index to time (ms)
	lagTimeMs = time(firstLagIndex);

	% Convert to BPM
	bpm = 60000 / lagTimeMs;
    end
end
