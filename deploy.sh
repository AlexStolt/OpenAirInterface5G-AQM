#!/bin/bash



ROOT=$(pwd)
CN=openairinterface5g-drql/ci-scripts/yaml_files/5g_rfsimulator
DRQL=openairinterface5g-drql/cmake_targets/ran_build/build/nr-softmodem
UE=openairinterface5g-drql/cmake_targets/ran_build/build/nr-uesoftmodem


THRESHOLD=0

if [ "$1" = "cn" ]; then
    cd $CN
    docker container prune
    sudo service docker restart
    docker compose up -d mysql oai-amf oai-smf oai-upf oai-ext-dn

elif [ "$1" = "ue" ]; then
    sudo $UE -r 106 --numerology 1 --band 78 -C 3619200000 --rfsim --sa --rfsimulator.serveraddr 127.0.0.1 --uicc0.imsi 208990100001100 -O conf/nrue.uicc.conf --rfsimulator.options chanmod
      
# OAI5G-DRQL with RIC
elif [ "$1" = "cu-drql-ric" ]; then
    # sudo gdb -ex run -q --args $DRQL -O conf/cu-ric.conf --sa
    sudo $DRQL -O conf/cu-ric.conf --sa

elif [ "$1" = "du-drql-ric" ]; then
    # sudo gdb -ex run -q --args $DRQL -O conf/du-ric.conf --sa --rfsim --rfsimulator.options chanmod --rfsimulator.modelname AWGN --telnetsrv
    sudo $DRQL -O conf/du-ric.conf --sa --rfsim --rfsimulator.options chanmod --rfsimulator.modelname AWGN --telnetsrv

elif [ "$1" = "ric" ]; then
    sudo flexric/build/examples/ric/nearRT-RIC

elif [ "$1" = "drql-train" ]; then
    python3.8 flexric/build/examples/xApp/python3/drql_xapp.py train

elif [ "$1" = "drql" ]; then
    python3.8 flexric/build/examples/xApp/python3/drql_xapp.py

elif [ "$1" = "monitor" ]; then
    python3.8 flexric/build/examples/xApp/python3/xapp_mac_rlc_pdcp_gtp_moni.py

elif [ "$1" = "ric-delay-du" ]; then
    python3.8 flexric/build/examples/xApp/python3/test_delay_settings_xapp.py DU

elif [ "$1" = "ric-delay-cu" ]; then
    python3.8 flexric/build/examples/xApp/python3/test_delay_settings_xapp.py CU
    
# Downlink traffic
elif [ "$1" = "ping" ]; then
    sudo ping -I oaitun_ue1 192.168.72.135 -i 0.1

elif [ "$1" = "udp" ]; then
    sudo ping -I oaitun_ue1 192.168.72.135 -c 1
    IP=$(ip addr show oaitun_ue1 | grep "inet\b" | awk '{print $2}' | cut -d/ -f1)
    iperf -su -B $IP -i 1 

elif [ "$1" = "dn" ]; then
    IP=$(ip addr show oaitun_ue1 | grep "inet\b" | awk '{print $2}' | cut -d/ -f1)
    docker exec -it rfsim5g-oai-ext-dn iperf -u -c $IP -i 1 -t 100 -b 16M

elif [ "$1" = "clean" ]; then
    rm ML/dataset/ -rf
    rm ML/helper_files/ -rf
    rm *.csv
fi

# Clean 
rm -f *.log
rm -f log.txt

cd $ROOT
