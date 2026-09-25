function out = melodymatching_singalong(model_estimate,fname, temp, par)
%function out = melodymatching(fname, temp, par)
    arguments
        model_estimate
        fname % filename
        temp % melody template
        par.onset % binary vector of note onset locations. Should like this for two notes: [1 0 0 0 0 1 0 0 0 0 0 0]
        par.firstnote %expected first MIDI note
        par.singalong_delay % technical delay in singalong trial before recording (default 3.5s)
        par.thres = [.001 .005 .01 .05 0.1]; % amplitude threshold for trimming
        par.minf0 = 30 % Hz - minimum expected F0
        par.maxf0 = 1000 % Hz - maximum expected F0
        par.hop = 1024 % was:2000 but crashed % samples - interval between estimates (default: 32; although 500 seems to work)
        par.tuningacc_thres = 10 % tuning accuracy score parameter: percentile used for thresholding amplitude
    end
    yinpar.minf0 = par.minf0;
    yinpar.maxf0 = par.maxf0;
    yinpar.hop = par.hop;
    if isfield(par,'onset')
        onset = par.onset;
    end
    % 1. Estimate and pitch and amplitude
    [x,fs]=audioread(fname);
    matlab_f0=pitch(x,fs,Method='PEF',range=[par.minf0 par.maxf0],WindowLength=par.hop,OverlapLength=0);
    if size(matlab_f0,2) == 2
        matlab_f0 = matlab_f0(:,1)';
    else
        matlab_f0 = matlab_f0';
    end
    pitch0 = 12*log2(matlab_f0/440)+69;
    loudness=acousticLoudness(x,fs,'SoundField','diffuse','TimeVarying',true);
    if size(loudness,2) == 2
        loudness = loudness(:,1)';
    else
        loudness = loudness';
    end
    % yinout=yin(fname,yinpar);
    % f0=yinout.f0;
    % pitch0=69+12*f0;
    pitch01=medfilt1(pitch0,3); % slight median filtering
    % amp=sqrt(yinout.pwr);
    Np = numel(pitch0);
    loudness1=interp1(linspace(0,1,numel(loudness)),loudness,linspace(0,1,Np),'previous');
    amp=loudness1/max(loudness1); % normalize max loudness

    M=length(pitch01);
    % rough xcorr to get a rhythmic error measure
    [xc lag] = xcorr(nan2zero(matlab_f0),nan2zero(model_estimate));

    % if we assume there is always a delay
    [~,I] = max(movmean(xc,10)); % small moving average
    xlags = (lag(I)*par.hop)/fs-par.singalong_delay; % positive if the participant is delayed wrt model

    % convert onset vector to alternating ones and zeros. Turns this ([1 0 0 0 0 1 0 0 0 0 0 0]) into (1 1 1 1 1 0 0 0 0 0 0 0]
    if isfield(par,'onset')
        onset1a=1;
        for k=2:length(onset)
            if onset(k)==0
                onset1a(k)=onset1a(k-1);
            else
                onset1a(k)=1-onset1a(k-1);
            end
        end
    end
    N=length(temp);


    %{
    % For rhythmic error estimation when singing along. Replace the NaNs in the pitch curve with the nearest nonmissing value
      pitch1a = fillmissing(pitch,'nearest');
      M1a=length(pitch1a);

    % For rhythmic error estimation when singing along. Interpolate template to match pitch curve length
      temp1a=interp1(linspace(0,1,N),temp,linspace(0,1,M1a),'previous');
      if isfield(par,'onset')
      onset1aa=interp1(linspace(0,1,N),onset1a,linspace(0,1,M1a),'previous');
      end
    %}

    opt_thres_ind = thres_optimize(par,pitch01,temp,onset1a,amp,N);
    thres = par.thres(opt_thres_ind);
    % 2. Trim audio based by amplitude thresholding
    ind=find(amp>thres);
    start=min(ind);
    stop=max(ind);
    pitch1=pitch01(start:stop);
    amp1=amp(start:stop);
    incl1=find(amp1>thres*nanmedian(amp1));
    M1=length(pitch1);

    % 3. Interpolate template to match pitch curve length
    temp1=interp1(linspace(0,1,N),temp,linspace(0,1,M1),'previous');
    if isfield(par,'onset')
        onset1=interp1(linspace(0,1,N),onset1a,linspace(0,1,M1),'previous');
    end
    % 4. Remove timepoints below threshold amplitude
    pitch2=pitch1(incl1);
    temp2a=temp1(incl1);
    if isfield(par,'onset')
        onset2=onset1(incl1);
    end
    amp2=amp1(incl1);

    % 5. Match pitch and template means
    temp2=temp2a+nanmean(pitch2)-nanmean(temp2a); % 2025-02-24 change mean() to nanmean() + fix last NaN
    if find(isnan(pitch2))==numel(pitch2)
        fprintf('Replacing NaNs with previous values; count=%d\n',sum(isnan(pitch2)));
        pitch2(find(isnan(pitch2)))=pitch2(find(isnan(pitch2))-1); %take previous value
    end

    % 6. Dynamic Time Warping
    metrics={'absolute','euclidean','squared','symmkl'};
    m=2;
    [d,idx,idy]=dtw(pitch2,temp2,metrics{m});
    pitch3=pitch2(idx);
    amp3=amp2(idx);
    temp3=temp2(idy);
    if isfield(par,'onset')
        onset3=onset2(idy);
    end

    % 7. Remove pitch outliers
    incl3=find(abs(pitch3-temp3)<2.5*std(pitch3-temp3));
    pitch4=pitch3(incl3);
    temp4a=temp3(incl3);
    if isfield(par,'onset')
        onset4=onset3(incl3);
    end
    amp4=amp3(incl3);
    M4=length(pitch4);

    % 8. Match pitch and template means
    temp4=temp4a+mean(pitch4)-mean(temp4a);

    % 9. Rhythm error score
    out.rhythmerror=sum(diff(idx)==0)/length(idx);

    % this part calculates rhythmic error score for 'singing along' trials (no audio trimming)
    pitch1a = pitch01;
    amp1a=amp;
    pitch1a(~ismember(1:numel(pitch01),start:stop)) = NaN;
    amp1a(~ismember(1:numel(amp),start:stop)) = NaN;
    incl1a=amp1>thres*nanmedian(amp1a);
    M1a=length(pitch1a);
    % interpolate
    temp1a=interp1(linspace(0,1,N),temp,linspace(0,1,M1a),'previous');
    % if inaudible begin and end, set those parts of template to NaN
    temp1a(~ismember(1:numel(pitch01),start:stop)) = NaN;
    % 4. Set timepoints below threshold amplitude to NaN
    pitch2a=pitch1a;
    pitch2a(~incl1a) = NaN;
    temp2aa=temp1a;
    temp2aa(~incl1a) = NaN;
    % 5. Match pitch and template means
    temp2aaa=temp2aa+nanmean(pitch2a)-nanmean(temp2aa); % 2025-02-24 change mean() to nanmean() + fix last NaN
    if find(isnan(pitch2a))==numel(pitch2a)
        fprintf('Replacing NaNs with previous values; count=%d\n',sum(isnan(pitch2)));
        pitch2a(find(isnan(pitch2a)))=pitch2a(find(isnan(pitch2a))-1); %take previous value
    end
    pitch2aa = pitch2a;
    temp2aaaa = temp2aaa;
    pitch2aa(isnan(pitch2a) | isnan(temp2aaa)) = [];
    temp2aaaa(isnan(pitch2a)| isnan(temp2aaa)) = [];

    %figure,plot(pitch2aa),hold on,plot(temp2aaaa),hold on,plot(temp2)
    % 6. Dynamic Time Warping
    [da,idxa,idya]=dtw(pitch2aa,temp2aaaa,metrics{m});
    pitch3a=pitch2aa(idxa);
    temp3a=temp2aaaa(idya);
    % 7. Remove pitch outliers
    incl3a=find(abs(pitch3a-temp3a)<2.5*std(pitch3a-temp3a));
    pitch4aa=pitch3a(incl3a);
    temp4aa=temp3a(incl3a);
    M4a=length(pitch4aa);
    % 8. Match pitch and template means
    temp4aaa=temp4aa+mean(pitch4aa)-mean(temp4aa);
    % 9. Rhythm error score for 'singing along trials'
    out.rhythmerror_singalong=sum(diff(idxa)==0)/length(idxa);
    % 10. delay of participant with respect to model
    out.rhythmerror_delay = xlags;


    % 10. Pitch error score 1: no segmenting, no trend removal
    % amplitude-weighted mean absolute error
    pe4=pitch4-temp4;
    out.pitcherror(1)=sum(amp4.*abs(pe4))/sum(amp4); % amplitude weighted mean abs error

    % 11. Pitch error score 2: no segmenting, trend removal
    pe4d=detrend(pe4);
    out.pitcherror(2)=sum(amp4.*abs(pe4d))/sum(amp4); % amplitude weighted mean abs error

    % 12. Segment pitch data based on template pitch changes
    if isfield(par,'onset')
        stop=[find(abs(diff(onset4))>0) length(onset4)]; % end of each segment
    else
        stop=[find(abs(diff(temp4))>0) length(temp4)]; % end of each segment
    end
    start=[1 stop(1:end-1)+1]; % beginning of each segment
    for k=1:length(start)
        pitch5(k)=median(pitch4(start(k):stop(k)));
        temp5(k)=temp4(start(k));
    end

    % 13. Pitch error score 3: segmenting, no trend removal
    pe5=pitch5-temp5;
    out.pitcherror(3)=mean(abs(pe5));

    % 14. Pitch error score 4: segmenting, trend removal
    pe5d=detrend(pe5);
    out.pitcherror(4)=mean(abs(pe5d));

    % 15. Pitch error score 5: parsons code distance
    pitch6=sign(round(diff(pitch5)));
    temp6=sign(diff(temp5));
    out.pitcherror(5)=sum(abs(pitch6-temp6));

    % 16. Magnitude of the deviation of the segment pitch jumps from model segment pitch jumps
    out.pitcherror(6) = mean(abs(diff(pitch5)-diff(temp5)));

    % 17. Pitch error score 7: tuning accuracy based on weighted mean resultant vector length (notes below the median amplitude are discarded). This measure is independent of the template

    amp5=max(0,amp-prctile(amp,par.tuningacc_thres)); % amplitude thresholding
    ind=find(isfinite(pitch0));
    pitch7=pitch0(ind);
    a=amp5(ind);
    x=a.*exp(i*2*pi*(pitch7-floor(pitch7)));
    out.pitcherror(7)=abs(sum(x)/sum(a));

    % 18. Pitch error score 8: Amount of key deviation (in semitones) between model and rendition. Positive/negative value: singing in higher/lower key than the model.
    out.pitcherror(8) = (nanmean(pitch2)-nanmean(temp2a)) - par.firstnote;

    % 19. Per-note pitch error
    out.pitcherror_per_note = abs(pe5);

    out.pitch = {pitch01 pitch1 pitch2 pitch3 pitch4 pitch5 pitch6 pitch7};
    out.temp = {temp temp1 temp2 temp3 temp4 temp5 temp6};
    if isfield(par,'onset')
        % convert alternating ones and zeros to onset vectors
        alt2on = @(x) [1 abs(diff(x))];
        out.onset = {onset alt2on(onset1) alt2on(onset2) alt2on(onset3) alt2on(onset4)};

    end
    out.amp={amp amp1 amp2 amp3 amp4 amp5};
end
function out = nan2zero(in)
    in(isnan(in)) = 0;
    out=in;
end
