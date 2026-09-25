function r = rms(v)
   % Compute RMS of a vector or matrix of norms
   v = v(:);
   r = sqrt(mean(v.^2));
end
