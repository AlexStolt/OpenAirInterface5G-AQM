import telnetlib
import time
import sys
import math
import matplotlib.pyplot as plt
import numpy as np

HOST = "127.0.0.1"
PORT = 9090

# Connect to the Telnet server
tn = telnetlib.Telnet(HOST, PORT)

min_i = 6
max_i = 30
min_time = 0.2
max_time = 0.6
mobility_path = [i for i in range(min_i, max_i + 1)]
mobility_path = mobility_path + mobility_path[::-1][1:-1]
bell_curve = np.exp(-((np.linspace(0, 2 * np.pi, len(mobility_path)) % (2 * np.pi)) - (2 * np.pi) / 2) ** 2 / (2 * 0.8 **2))
bell_curve = (1 - (min_time + (1 - max_time))) * bell_curve / np.max(bell_curve)
bell_curve = bell_curve + min_time


i = 0
while True:
    command = f"channelmod modify 1 ploss {mobility_path[i]}"
    sleep_duration_s = bell_curve[i]
    
    print(f'Run Command {command} for {sleep_duration_s} seconds...')
    tn.write(command.encode('ascii') + b"\n")
    
    time.sleep(sleep_duration_s)
    i = (i + 1) % len(mobility_path)