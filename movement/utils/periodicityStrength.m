function periodregularity = periodicityStrength(accel)
% computePeriodRegularity  Computes a measure of signal periodicity
%   periodregularity = computePeriodRegularity(z)
%
%   Input:
%       accel - accelerometer (first PCA component) and time
%   Output:
%       periodregularity - ratio of the largest nonzero-lag autocorrelation 
%                          peak to the zero-lag autocorrelation value

    %Removing time from accelerometer matrix
    accel = accel(:,2:end);

    % Autocorrelation
    xc0 = xcorr(accel);
    N0 = length(xc0);
    xc = xc0((N0+1)/2:end);  % keep only nonnegative lags

    % Find peaks
    peaklags = find(diff(sign(diff(xc))) < 0); % indices of nonzero peaks

    % Handle case where no peaks are found
    if isempty(peaklags)
        periodregularity = 0;
    else
        % Period regularity
        periodregularity = max(xc(peaklags)) / xc(1);
    end
end
