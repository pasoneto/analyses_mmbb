function eff_dim = effectiveDimensionality(accel)
    % Function to estimate the effective dimensionality using a productory
    %
    % Inputs:
    %   X - n x m matrix (data matrix)
    % Outputs:
    %   eff_dim - Effective dimensionality

    % Step 1: Compute the covariance matrix
    accel = accel(:, 2:end); %Get only accelerometer
    CovMatrix = cov(accel);

    % Step 2: Compute the eigenvalues of the covariance matrix
    eigenvalues = eig(CovMatrix);

    % Step 3: Normalize the eigenvalues to get proportions
    lambda_sum = sum(eigenvalues);
    normalized_lambda = eigenvalues / lambda_sum;

    % Step 4: Compute effective dimensionality using the productory
    eff_dim = 1; % Initialize productory
    for j = 1:length(normalized_lambda)
        eff_dim = eff_dim * (normalized_lambda(j)^(-normalized_lambda(j)));
    end
end
