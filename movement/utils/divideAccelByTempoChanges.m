function windows = divideAccelByTempoChanges(accel, tempoChanges)

    % Assume accel(:,1) contains the time values to compare
    time = accel(:,1);

    % First window
    windows = {accel(time <= tempoChanges(1), :)};

    % Middle windows
    for i = 1:length(tempoChanges)-1
        lowerBound = tempoChanges(i);
        upperBound = tempoChanges(i+1);

        rows = time > lowerBound & time <= upperBound;
        windows{end+1} = accel(rows, :);
    end

    % Last window
    rows = time > tempoChanges(end);
    windows{end+1} = accel(rows, :);
end
