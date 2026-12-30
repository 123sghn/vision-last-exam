# Measuring the aperture of the C chain

Chang Luo and Nobuyuki Umetani, [CT2Yarn: micro-CT scans of crocheted samples](https://doi.org/10.5281/zenodo.22822228), CC BY 4.0. Their [project page](https://chang9luo.github.io/CT2Yarn/) shows the physical samples. This task uses `C_chain_stiches.nrrd` from their [processed release](https://github.com/chang9luo/ct2yarn/releases/tag/data-processed-v1), with the spelling in the archive. The file contains denoised scanner measurements. The source SHA-256 is `2a4684d4fe7b69602d914fafbaa9eb862f1216447181e5b19a120261220dbbd9`.

## From the scanner to the workspace

The artist's loop is measured in the [processed NRRD](https://github.com/chang9luo/ct2yarn/releases/download/data-processed-v1/C_chain_stiches.nrrd). Retain every complete 4 × 4 × 4 block from the origin. For a block sum S, export min(255, floor(S/2000)) as an 8-bit gray level. Thus threshold 32 represents a mean reading of at least 1000 in the 64 underlying samples. The threshold is a reproducible measurement convention on the denoised volume. Each PNG is a direct axial cross-section. There are no projected or drawn views, markers, wires or hidden plates. The files all describe the same opening. The complete crop is 297 × 462 × 99 sites.

## Reproduce and certify

Run `python authoring/rebuild.py C_chain_stiches.nrrd` with NumPy, SciPy and OpenCV. It verifies the archive digest and all 99 arrays, then independently enumerates the complete set of optimal axes without importing the solver. There are 463,101 material points. The largest bounded opening in projection has 649 columns. After enforcing the scan and angle limits, 4,814,867 midpoint and direction combinations are possible. The largest vertical clearance is 9. The inclined maximum is 14. The checker accepts every one of the 655 maximizing axes, around 0.014% of the legal choices.

The half-segment has integer direction d = (u,v,49). For an offset w from the midpoint set D = d·d, S = w·w and P = |d·w|. When P ≤ D, the exact test for radius r is (S−r²)D ≥ P². Otherwise compare S+D−2P with r². A midpoint bound can discard every direction there. All segments stay within 70 units of their midpoint. Beyond this distance plus the midpoint bound, no site can change the rounded clearance. The exhaustive check uses integer comparisons and sorted batches of nearby sites. The independent solution uses a spatial index to find blocking sites, then removes whole families of directions blocked by the same sites.

The 45 degree limit keeps this a through-depth survey. Whole steps avoid claims of sub-sample metrology. This is a digital clearance measured on real scanner points, with no physical insertion or predicted textile deformation. The search and threshold were developed with access to the volume. A deterministic geometry routine can solve the question once it reads the slices correctly. This limits the demonstrated visual difficulty.

## Current offline evaluation

[Two independent attempts on this instruction](pilot/README.md) include raw responses, scores, diagnostics and a replay script.
