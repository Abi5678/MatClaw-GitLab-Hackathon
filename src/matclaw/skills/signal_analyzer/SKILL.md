# Signal Analyzer

## Purpose
Perform FFT-based spectral analysis on any numeric signal in the MATLAB workspace.
Identifies dominant frequencies, harmonics, noise floor, and signal-to-noise ratio (SNR).
Saves a power spectrum plot to `data/plots/` for review.

## When to Use
- User asks to "analyze signal", "run FFT", "check frequency content", "spectrum of X"
- After running a simulation or loading sensor data to inspect signal quality
- When diagnosing oscillations, resonances, or interference in a measured signal
- Before designing a filter (need to know what frequencies to remove)

## Inputs
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `signal_name` | str | `"x"` | Name of the workspace variable holding the signal (1-D numeric array) |
| `fs` | float | `1000.0` | Sampling frequency in Hz |
| `n_harmonics` | int | `3` | How many harmonic peaks to report beyond the fundamental |
| `plot` | bool | `True` | Whether to save a power-spectrum plot |

## Outputs
```json
{
  "dominant_freq_hz": 60.0,
  "snr_db": 42.1,
  "harmonics_hz": [120.0, 180.0, 240.0],
  "sample_count": 10000,
  "fs": 1000.0,
  "plot_path": "data/plots/spectrum_x_20260320_120000.png",
  "interpretation": "Dominant frequency 60 Hz (possible power-line interference). SNR 42 dB — clean signal."
}
```

## Constraints
- Signal must be a 1-D numeric array in the MATLAB base workspace
- Requires Signal Processing Toolbox for `pwelch`; falls back to plain `fft` if unavailable
- Minimum 64 samples required for meaningful FFT

## RPI Loop
1. **Research**: Query workspace for numeric arrays > 64 elements; check for Signal Processing Toolbox
2. **Plan**: Select target variable and estimate Fs; decide plot filename
3. **Execute**: Run `signal_fft.m` template, parse results, save plot, return structured summary
