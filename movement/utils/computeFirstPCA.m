function pca_accel = computeFirstPCA(accel)
% computeFirstPCA  Extracts the first principal component from acceleration data
%   pca_accel = computeFirstPCA(accel)
%
%   Input:
%       accel - matrix with time in the first column and acceleration values in subsequent columns
%   Output:
%       pca_accel - first principal component time series

    % Remove time column
    accel_wt = accel(:, 2:end);

    % Perform PCA
    [coeff, score, latent] = pca(accel_wt);

    % Take the first principal component
    pca_accel = [accel(:, 1), score(:, 1)]; %time + first component
end
