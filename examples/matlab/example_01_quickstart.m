%% Multiplex-NBS quick start (MATLAB)
% Run from the repository folder. Adds the toolbox to the path, loads the
% bundled brain demo and runs Multiplex-NBS.
%
% The demo is an open human structural connectome (32 nodes) with 40
% simulated participants in two groups and 8 frequency bins (4-18 Hz).
% Group 1 was simulated to be higher along a left sensorimotor-parietal
% chain at 8-12 Hz.

addpath(fullfile(pwd, 'matlab'));

d = mnbs_load_demo('brain-network');
fprintf('%d observations, %d nodes, %d frequency bins\n', ...
    numel(d.W), size(d.W{1}, 1), size(d.W{1}, 3));

% Choose the threshold, tail and component measure before looking at results.
% Use at least 5000 permutations for anything you report; 999 keeps this fast.
opts = struct( ...
    't0', 3, ...                       % primary threshold on the t statistic
    'tail', 'right', ...               % group 1 > group 2
    'clusterMetric', 'extent', ...     % component size = nodes summed across layers
    'layerAdjacency', 'consecutive', ...% Multiplex-NBS: link a node to itself across bins
    'nPerm', 999, 'rngSeed', 1, ...
    'axisName', d.axisName, 'axisUnit', d.axisUnit, 'axisValues', d.axisValues);

result = mnbs_analyze(d.W, d.group, opts);

% Significant components (corrected p <= opts.alpha)
disp(result.significant)

% Details of each significant component
for k = find(result.pvalues <= 0.05)
    c = result.clusters(k);
    times = result.axis.values(c.layerBins);
    fprintf('Component %d: p_FWE = %.3g, extent %d nodes across layers, %d distinct nodes, %g-%g %s\n', ...
        c.id, c.p_FWE, c.extent, numel(c.nodes), times(1), times(end), result.axis.unit);
    fprintf('  nodes: %s\n', strjoin(d.nodeLabels(c.nodes), ', '));
end

save('quickstart_result.mat', 'result');
