function out = singing_accuracy(model_yinout,fname,temp,onset,firstnote,singalong_delay,options)
% meant for singalong
    arguments
        model_yinout
        fname
        temp  % note template for all onsets
        onset % onset times, including offset of last note
        firstnote % first MIDI note of the model
        singalong_delay ; % in s; delay during singalong trial
        options.sr = 44100; % hz
    end
    onset_times_raw = onset;
    note_temp = temp;
    onset_times = onset_times_raw - onset_times_raw(1);
    sr = options.sr;
    npoints = sr*onset_times(end);
    x = linspace(onset_times(1),onset_times(end),npoints);
    onesvec = ones(1,numel(onset_times));
    onezerovec = [onesvec; ~onesvec];
    onsetvec = [onset_times; onset_times+1/sr];


    y = interp1(onsetvec(:), onezerovec(:), x','previous'); % binary vector containing ones at onset times.
    y(end) = 0;

    y = [1; abs(diff(y))];
    if (numel(note_temp)<2)
        % special case, single note => all zeros
        y_notes = zeros(size(y)); % template
    else
        % default case, interpolate template
        y_notes = interp1(onset_times(1:end-1), note_temp(:), x','previous','extrap'); % template
    end

    %plot(x,y_notes),hold on, stem(x,y*max(note_temp))
    out = melodymatching_singalong(model_yinout,fname, y_notes, onset=y,firstnote=firstnote,singalong_delay=singalong_delay);
end
