# Breathing Rate from Heart Rate Variability

Estimate breathing rate from RR intervals, the times between heartbeats, using only NumPy, SciPy and pandas.

The heart speeds up slightly on each inhale and slows down on each exhale. That rhythm is visible in RR intervals, so its dominant frequency gives an estimate of the breathing rate without a respiration sensor.

![Breathing rate over time estimated with Welch and FFT, and the difference between them](imgs/method_comparison.png)

## How it works

1. **Build a timeline.** RR intervals are summed up from the first timestamp and interpolated to a uniform 4 Hz signal.
2. **Remove the trend.** A linear detrend takes out slow heart rate drift.
3. **Keep the breathing band.** A 4th-order Butterworth bandpass keeps 0.15–0.4 Hz, or 9–24 breaths per minute. It runs forward and backward, so it adds no delay.
4. **Find the peak.** For each 60-second window, moved in 15-second steps, the strongest frequency in the Welch power spectrum is the breathing rate.

![RR signal before and after detrending and filtering, and its power spectrum](imgs/signal_processing.png)

## Results

The sample recording has 3,957 heartbeats over 52 minutes, with an average heart rate of 76 beats per minute. The script produces 204 estimates:

| Breaths per minute | |
|---|---|
| Median | 12.0 |
| Mean | 12.7 |
| Standard deviation | 2.6 |
| Range | 9–20 |

There is no reference respiration signal for this recording, so these numbers describe the output, not its accuracy.

### Welch and FFT

The [notebook](notebooks/breath-rate-from-hrv.ipynb) compares Welch with a plain FFT on the same windows. The two agree exactly in 67% of windows and within 1 breath per minute in 81%. The largest gap is 8.

### Window size

Longer windows tend to give a smoother curve but react more slowly to changes. The median barely moves.

| Window | Median, breaths/min | Mean change between neighbouring estimates |
|---|---|---|
| 30 s | 12.0 | 1.7 |
| 45 s | 12.0 | 1.3 |
| 60 s | 12.0 | 1.1 |
| 90 s | 12.2 | 1.2 |
| 120 s | 12.2 | 0.8 |

![Breathing rate estimates for window sizes from 30 to 120 seconds](imgs/window_size.png)

## Run it

```bash
conda env create -f environment.yml
conda activate hrv-breathing
python script.py
```

The script reads `data/breathing_rate_estimation.json`, prints the estimates with summary statistics and writes `data/breathing_rate_output.csv`.

The notebook was run on Kaggle. To run it locally, pass the path to the data: `load_hrv_data('../data/breathing_rate_estimation.json')`.

### Input

A JSON list of records:

```json
[
  {"ts": 1749699660.0082998, "hr": 76, "rr": [791]},
  {"ts": 1749699660.999117, "hr": 76, "rr": [755]}
]
```

- `ts`: Unix timestamp in seconds
- `hr`: heart rate in beats per minute
- `rr`: list of RR intervals in milliseconds

### Output

A CSV file with one row per window. `time` is the middle of the window in Pacific Daylight Time (UTC−7) and `bpm` is the breathing rate in breaths per minute.

```csv
time,bpm
20:41:30,15.0
20:41:45,16.0
20:42:00,17.0
```

## Repository

```text
├── script.py                              # RR intervals in, breathing rate CSV out
├── notebooks/breath-rate-from-hrv.ipynb   # exploration, method and window comparison
├── data/breathing_rate_estimation.json    # sample recording
├── data/breathing_rate_output.csv         # script output for the sample
├── imgs/                                  # plots from the notebook
└── environment.yml                        # conda environment
```

## Limitations

- **Resolution is 1 breath per minute.** A 60-second window cannot separate finer steps with this method.
- **Breathing outside 9–24 breaths per minute is not detected.** In 22 of the 204 windows the estimate sits at the lower limit of 9, so the true rate there may be lower.
- **Welch does not average here.** The segment is as long as the 60-second window, so the result equals a single Hann-windowed periodogram.
- **The input must be clean.** There is no artifact or ectopic beat correction. Recordings at rest or during light activity suit the method best.
- **Not for medical use.** Breathing rate from heart rate variability is noisy and depends on the person and the signal quality.

This started as a coding test, so the approach is deliberately simple. More robust methods exist if you need higher accuracy.
