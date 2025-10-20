function r = rms(accel)
   accel = accel(:,2); %Remove time
   rowNorms = vecnorm(accel, 2, 2);   % 2-norm (Euclidean) of each row, Nx1 vector
   r = sqrt(mean(rowNorms.^2));  % RMS of the row norms
end
