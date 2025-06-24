# quick script for extracting breathing rate from RR interval data
# ------------------------------------------------------------------
# just takes a json with timestamps and rr intervals,
# resamples it to a uniform timeline, cleans it up,
# and finds breathing rate using a bandpass filter + welch

# test task reqs:
# - input: json file with timestamp (ts), heart rate (hr), and RR intervals (rr)
# - output: csv file with time (hh:mm:ss in pdt) and breathing rate (bpm, 1 decimal)
# - calculate breathing rate every 15 seconds (sliding window)
# - no black-box libs for breathing rate — only numpy, scipy, sklearn etc allowed
# - code should be standalone and easy to run
# - well-documented so you get the logic behind every step

# I haven’t solved tasks like this before, but I made a quick research to see how it’s generally done.  
# I get that breathing rate estimation from HRV is an open research problem, and people can throw all kinds 
# of fancy ML or signal processing at it. But that wasn’t the ask here, and time was short.

# I’m not totally sure how the results will compare to LLM-generated ones, but here is my solution.

import json
import numpy as np
import pandas as pd
from scipy import signal
from datetime import datetime, timezone, timedelta

def load_data(filename):
    with open(filename, 'r') as f:
        data = json.load(f)
    
    # list of all RR intervals
    all_rr = []
    time = data[0]['ts']
    
    for item in data:
        for rr in item['rr']:
            all_rr.append({'time': time, 'rr': rr, 'hr': item['hr']})
            time = time + rr / 1000.0  # add milliseconds
    
    return pd.DataFrame(all_rr)

def make_uniform(df):
    # Make uniform data from non-uniform
    times = df['time'].values
    rr_values = df['rr'].values
    
    # create uniform time grid
    start = times[0]
    end = times[-1]
    new_times = np.arange(start, end, 0.25)  # every 0.25 sec = 4 Hz
    
    # interpolate
    new_rr = np.interp(new_times, times, rr_values)
    
    return new_times, new_rr

def breathing_filter(rr_data):
    # here we remove the trend from the rr_data
    # because the heart rate can slowly drift due to activity or other stuff
    # if we don't remove this slow trend, it'll dominate the signal and mess up the breathing detection

    no_trend = signal.detrend(rr_data, type='linear')
    
    # filter for breathing frequencies (0.15-0.4 Hz)
    nyq = 2.0  # half of 4 Hz
    low = 0.15 / nyq
    high = 0.4 / nyq
    
    # here we build a bandpass filter that only lets through breathing-related frequencies
    # (around 0.15-0.4 Hz), because we don't care about slower or much faster changes

    b, a = signal.butter(4, [low, high], btype='band')
    
    # filtfilt applies the filter forward and backward
    # this way we don't shift the phase of the signal (no delays)

    filtered = signal.filtfilt(b, a, no_trend)
    
    return filtered

def calc_breathing_rate(filtered_data, times):
    # Calculate breathing rate in chunks
    window_size = 240  # 60 sec * 4 Hz = 240 points
    step = 60  # 15 sec * 4 Hz = 60 points
    
    result_times = []
    result_rates = []
    
    # go through windows
    i = 0
    while i + window_size <= len(filtered_data):
        # take chunk of data
        chunk = filtered_data[i:i + window_size]
        chunk_time = times[i + window_size // 2]
        
        # remove mean
        chunk = chunk - np.mean(chunk)
        
        # spectrum
        # welch is used here to estimate the dominant frequency (and hence the breathing rate)
        # it's basically making a quick 'frequency scan' of the signal chunk
        # and telling us which frequency is the strongest 
        # there are fancier methods (wavelets, parametric), but welch is a standart pick

        freqs, power = signal.welch(chunk, fs=4.0, nperseg=min(512, len(chunk)))
        
        # look for peak in breathing range
        breathing_freqs = freqs[(freqs >= 0.15) & (freqs <= 0.4)]
        breathing_power = power[(freqs >= 0.15) & (freqs <= 0.4)]
        
        if len(breathing_power) > 0:
            # find maximum
            max_idx = np.argmax(breathing_power)
            peak_freq = breathing_freqs[max_idx]
            breathing_per_min = peak_freq * 60.0
        else:
            breathing_per_min = float('nan')
        
        result_times.append(chunk_time)
        result_rates.append(breathing_per_min)
        
        i += step
    
    return result_times, result_rates

if __name__ == "__main__":
    print("loading file")
    df = load_data('data/breathing_rate_estimation.json')
    
    uniform_times, uniform_rr = make_uniform(df)
    filtered = breathing_filter(uniform_rr)
    br_times, br_rates = calc_breathing_rate(filtered, uniform_times)
    
    print("\nresults:")
    for t, rate in zip(br_times, br_rates):
        # pdt is utc-7
        dt = datetime.fromtimestamp(t, tz=timezone.utc) + timedelta(hours=-7)
        time_str = dt.strftime('%H:%M:%S')
        
        if not np.isnan(rate):
            print(f"{time_str}   {rate:.1f}")
        else:
            print(f"{time_str}   ???")

    # quick sanity check stats - nice to have when you're inspecting results
    # breathing rate shouldn't be jumping wildly, so this gives you a sense
    # if something went off the rails
    
    good_rates = [r for r in br_rates if not np.isnan(r)]
    
    if len(good_rates) > 0:
        print(f"average: {np.mean(good_rates):.1f}")
        print(f"median: {np.median(good_rates):.1f}")
        print(f"min-max: {np.min(good_rates):.1f} - {np.max(good_rates):.1f}")
        print(f"std dev: {np.std(good_rates):.1f}")
        print(f"good measurements: {len(good_rates)} out of {len(br_rates)}")
    else:
        print("couldn't calculate breathing rate")
        
    # save results to data/breathing_rate_output.csv
    results_for_file = []
    
    for t, rate in zip(br_times, br_rates):
        dt = datetime.fromtimestamp(t, tz=timezone.utc) + timedelta(hours=-7)
        results_for_file.append({"time": dt.strftime("%H:%M:%S"), 
                                "bpm": rate if not np.isnan(rate) else None})

    result_df = pd.DataFrame(results_for_file)
    result_df.to_csv("data/breathing_rate_output.csv", index=False)