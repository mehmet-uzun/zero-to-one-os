# From raw 1D NMR FID to a spectrum you can interpret

Use this only when the input is a raw complex FID, not a printed peak list or a processed spectrum. Wrong phase, baseline or ppm calibration silently corrupts shifts and integral ratios, which are the inputs to step 3 of the spectra workflow in SKILL.md. If a peak list is given, skip this file.

## Requirements

Optional: `pip install nmrglue numpy scipy` (Python 3.12 or newer, NumPy 2 or newer). Installation needs network access; processing is local. Pin versions in the report. If a package is missing, print the install command and stop; do not describe a spectrum you did not compute.

## Establish these from the acquisition record, never from array length

| Item | Why |
|---|---|
| Spectral width (Hz) | sets the ppm step |
| Observation frequency (MHz, positive) | converts Hz to ppm |
| Carrier / transmitter offset (ppm) | centers the axis |
| Observed nucleus | sanity check against expected shift range |
| Complex sign convention | a mirrored spectrum about the carrier means the wrong sign |
| Digital filter or group delay already removed? | removing it twice distorts phase |
| Sampled uniformly, complex, 1D, unprocessed? | echo, non-uniform, real-only or already transformed data need a different derivation |

Keep the raw FID and the vendor files untouched; hash them and record reader versions. A readable array is not proof of a correctly decoded FID. Vendor imports (Bruker, Varian, JEOL) must be checked against a trusted processed spectrum before relying on them.

## Processing order

1. Conjugate the data if the convention is the opposite of the one the pipeline assumes. Test with a known reference peak (solvent residual or internal standard); reversing the plotted axis does not fix the data-to-ppm mapping.
2. Scale the first point (0.5 is typical for causal data; acquisition may demand another value).
3. Exponential apodization with nonnegative line broadening in Hz. Note nmrglue's `proc_base.em` takes `lb / spectral_width`, not Hz.
4. Zero fill to an even size at least as large as the FID. This interpolates; it does not add acquired resolution.
5. FFT, then manual phase `phase0 + phase1 * index / N` (index 0 is the high-ppm edge, no implicit pivot). There is no automatic phasing; adjust by eye while inspecting both real and imaginary channels, because a positive-looking real spectrum does not prove absorption mode across the whole bandwidth.
6. ppm axis: first sample at `carrier_ppm + SW / (2 * obs)`, step `-SW / (N * obs)`. The axis descends, so plot with high ppm on the left. `unit_conversion` wants the carrier in Hz (`carrier_ppm * obs`).
7. Baseline: fit a first-order polynomial only on explicitly chosen signal-free ppm regions (at least two regions, several points). Fitting through signals biases integrals; broad resonances can be mistaken for baseline.
8. Peak candidates: local maxima above a fraction of the largest positive peak. These are candidates, not assignments; solvent signals can hide weak peaks at the default threshold.
9. Integrals: trapezoid over each stated ppm region along increasing ppm, endpoints interpolated, regions wholly inside the axis.

Minimal sketch, assuming `fid`, `sw`, `obs`, `car`, `lb`, `size`, `p0`, `p1` are already set from the record:

```python
import numpy as np, nmrglue as ng
d = fid.astype(np.complex128); d[0] *= 0.5
d = ng.proc_base.em(d, lb=lb / sw)
s = ng.proc_base.ps(ng.proc_base.fft(ng.proc_base.zf_size(d, size)), p0=p0, p1=p1)
ppm = ng.fileiobase.unit_conversion(size, False, sw, obs, car * obs).ppm_scale()
```

## Reading the result

- A negative integral is diagnostic evidence of a phase or baseline problem. Do not take absolute values; rephase or revisit baseline regions.
- Integral areas are arbitrary signal times ppm. Ratios between regions are usable for proton counting only when relaxation is complete; for quantitative work establish relaxation delay, pulse angle, saturation and a referenced standard, and report the uncertainty. Do not convert areas to molecule counts without that.
- Check sensitivity: reprocess with less line broadening, with and without baseline regions, and with shifted integration bounds. If conclusions flip, report the range.
- Verify calibration against a known peak (residual solvent, TMS, internal standard). A reference offset updates the carrier and is recorded; moving a plot label alone does not move integration limits.
- Hand the verified shifts, multiplicities and integral ratios to step 3 of the spectra workflow, and combine them with formula, DoU, IR and MS. Never assign a structure from this processing alone.

## Regression check for a processing script

Generate a synthetic FID, process it, and confirm known answers. Example: resonances at 3 and 7 ppm with a 1:2 amplitude ratio, SW 4000 Hz, 400 MHz, carrier 5 ppm, 8192 points, decay `exp(-pi * 2 * t)`, sign `exp(-2j * pi * (ppm - 5) * 400 * t)`. Peak positions must land within 0.001 ppm and the integral ratio must match the analytic area ratio. This tests the arithmetic, not the spectrometer or the sample.

## Limits

Multidimensional data, non-uniform sampling, line-shape fitting, multiplet grouping, automatic phasing and automatic assignment are out of scope here. Experimental vendor-format import was not validated by the source this guidance comes from.
