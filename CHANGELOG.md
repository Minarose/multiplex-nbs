# Changelog

## 0.1.0 (unreleased)

First public release.

- Classic, layer-wise and multiplex network-based statistics with permutation
  family-wise error control; two-sample, paired, one-sample and GLM (t and F) designs.
- Component extent, mass or intensity in every method. Intensity (as in NBS Connectome)
  is mass with the threshold subtracted from each edge, chosen in the apps with
  "Subtract the threshold from each edge" under Mass. 9,999 permutations by default.
- Desktop app for macOS (Apple silicon and Intel) and Windows: data import (combined
  files or one ZIP per group), model set-up, results with layer profile, node × layer,
  glass-brain, all-layers and null-distribution figures, and exports. Light, Dark and
  Mono modes.
- Desktop results: a component menu beside the figures, all significant components in one
  node × layer grid with a choice of colours, and a merged-layers view of the brain.
- Consistent graph terms throughout: nodes and edges. Extent counts edges in Classic NBS,
  nodes in Layer-wise NBS and nodes across layers in Multiplex-NBS, with the number of
  distinct nodes shown separately. Field and column names in saved files are unchanged.
- Python package `multiplex_nbs` with documented functions, a command line
  (`multiplex-nbs`) and optional matplotlib figures.
- MATLAB toolbox (`mnbs_*` functions) with help text, a GUI and a self-test.
- Bundled practice datasets shared by the app, Python and MATLAB. All four use frequency
  layers, 4–18 Hz.
