#!/bin/bash

DELAY=$1

# Define a cleanup function to handle the termination of processes.
cleanup() {    
    if [ "$DELAY" = "delay" ]; then
        echo "Clearing delay..."
        ./delay.sh clear
    fi
    
    echo "Stopping iperf..."
    kill $iperf_pid
    
    # Kill the mobility process when the client exits
    echo "Stopping mobility..."
    kill $(ps aux | grep "python3 scripts/mobility.py" | awk '{print $2}')

    pkill -P $$ 
    exit 0
}

# Set up a trap to call cleanup() when a SIGINT is received.
trap cleanup SIGINT

# Ensure the results directory exists.
mkdir -p results
echo -n "" > throughput.txt
echo -n "" > latency.txt
echo -e "\033[32m+++ Cleared throughput.txt and latency.txt\033[0m"

if [ -z "$1" ]; then
  echo "./client.sh [delay|no-delay]"
  exit 1
fi

if [ "$DELAY" = "delay" ]; then
    echo -e "\033[32m+++ Adding Delay\033[0m"
    ./delay.sh add
fi

# Perform a single ping operation and check if it succeeds.
sudo ping -I oaitun_ue1 192.168.72.135 -c 1
if [ $? -ne 0 ]; then
    echo "Initial ping failed. Exiting the script."
    ./delay.sh clear
    exit 1
fi

# Get the IP address of the interface 'oaitun_ue1'
IP=$(ip addr show oaitun_ue1 | grep "inet\b" | awk '{print $2}' | cut -d/ -f1)
if [ -z "$IP" ]; then
    echo "Failed to retrieve IP address. Exiting the script."
    ./delay.sh clear
    exit 1
fi

# Start iperf in server mode, bound to the retrieved IP, outputting to a file, running in the background.
iperf -su -B $IP -i 1 > throughput.txt &
iperf_pid=$!

# Start a continuous ping with an interval of 0.1 seconds, outputting to a file.
sudo ping -I oaitun_ue1 192.168.72.135 -i 0.1 > latency.txt 

# Loop until the number of lines in throughput.txt is greater than 6
while [ $(wc -l < throughput.txt) -le 8 ]
do
    echo "Waiting for enough throughput data..."
    sleep 0.1  # Delay to prevent high CPU usage
done

echo "Started receiving UDP DL traffic from DN, starting to Ping DN from UE...."
