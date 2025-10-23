#!/bin/bash

echo -e "\033[32m+++ Adding Mobility\033[0m"
python3 scripts/mobility.py &
mobility_pid=$!

IP=$(ip addr show oaitun_ue1 | grep "inet\b" | awk '{print $2}' | cut -d/ -f1)
docker exec -it rfsim5g-oai-ext-dn iperf -u -c $IP -i 1 -t 100 -b 10M
