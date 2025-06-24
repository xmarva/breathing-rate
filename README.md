# HRV-based Breathing Rate Estimation

Got some RR interval data and need to estimate breathing rate? This repo has a solution using:
- Bandpass filtering (0.15-0.4 Hz for breathing frequencies)  
- Welch power spectral density estimation
- Sliding window analysis (60s windows, 15s steps)

Limitations:
- Assumes clean ECG data (no major artifacts)
- Works best with resting/light activity data
- Breathing rate estimation from HRV is inherently noisy
- Results depend on signal quality and individual physiology

Note:
This was originally a coding test solution. The approach is straightforward and works reasonably well, but there are definitely more sophisticated methods out there if you need higher accuracy.

For better use, you'd probably want to add more robust aproaches. But sometimes simple and reliable beats complex and fragile.

## Files

```
data/
├── breathing_rate_estimation.json    # input data (timestamps, HR, RR intervals)
└── breathing_rate_result.csv         # output results (time, breathing rate)

notebooks/
└── breath-rate-from-hrv.ipynb       # research notebook with some plots and exploration

script.py                             # standalone script for production use
```

## Environment

```bash
# set up environment
conda env create -f environment.yml
conda activate hrv-breathing

# run the main script
python script.py
```

## Input Format

JSON file with entries like:
```json
[
  {"ts": 1749699660.0082998, "hr": 76, "rr": [791]},
  {"ts": 1749699661.988418, "hr": 77, "rr": [751, 747]},
  ...
]
```

- `ts`: timestamp (unix time)
- `hr`: heart rate (bpm) 
- `rr`: list of RR intervals in milliseconds

## Output Format

CSV with time (HH:MM:SS in PDT) and breathing rate (bpm):
```csv
time,bpm
14:21:00,16.2
14:21:15,15.8
14:21:30,16.5
...
```