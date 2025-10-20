function accel_resamp = resampleAccel(accel)
% resampleAccel  Resamples unevenly sampled accelerometer data to uniform rate
%
%   accel_resamp = resampleAccel(accel)
%
%   Inputs:
%       accel - N×4 matrix, first column = time (ms), next 3 columns = signals
%
%   Output:
%       accel_resamp - M×4 matrix, resampled [time(ms), x, y, z]
%
%   Notes:
%       - Uses linear interpolation
%       - Time vector returned is uniform in ms
%       - Extrapolation is not performed (values outside input range are NaN)

    %Target sampling rate (Hz)
    FS = 100;

    % Extract time and signal
    t_orig = accel(:,1);
    x_orig = accel(:,2:end);

    % New uniform time base (ms)
    t_resamp = (t_orig(1) : 1000/FS : t_orig(end))';

    % Interpolate onto uniform grid
    [t_unique, ia] = unique(t_orig, 'stable');  % get unique times, preserving order
    x_unique = x_orig(ia, :);                   % keep all columns aligned
    x_resamp = interp1(t_unique, x_unique, t_resamp, 'linear');

    % Combine back
    accel_resamp = [t_resamp, x_resamp];
end
