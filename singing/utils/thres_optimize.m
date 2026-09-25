function opt_thres_ind = thres_optimize(par,pitch,temp,onset1a,amp,N)
    for kk = 1:numel(par.thres)
        thres = par.thres(kk);
        % 2. Trim audio based by amplitude thresholding
        ind=find(amp>thres);
        start=min(ind);
        stop=max(ind);
        pitch1=pitch(start:stop);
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
        rhythmerror(kk)=sum(diff(idx)==0)/length(idx);
    end
    [~,opt_thres_ind]= min(rhythmerror);
end
