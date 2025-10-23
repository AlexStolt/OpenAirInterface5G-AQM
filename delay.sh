INTERFACE=lo
DELAY=5ms
CU=7010
DU=7020


if [ $1 = clear ];
then 
    sudo tc qdisc del dev lo root
elif [ $1 = add ];
then
    sudo tc qdisc add dev lo root handle 1: prio priomap 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0
    sudo tc qdisc add dev lo parent 1:2 handle 20: netem delay $DELAY
    
    # CU - DU
    # sudo tc filter add dev lo parent 1:0 protocol ip u32 match ip sport 2152 0xffff flowid 1:2  # Data (127.0.0.3:2152 (DU) -> 127.0.0.4:2152 (CU))
    # sudo tc filter add dev lo parent 1:0 protocol ip u32 match ip dport 2152 0xffff flowid 1:2  # Data (127.0.0.4:2152 (DU) -> 127.0.0.3:2152 (CU))

    # sudo tc filter add dev lo parent 1:0 protocol ip u32 match ip sport 38472 0xffff flowid 1:2 # Control (SCTP)
    # sudo tc filter add dev lo parent 1:0 protocol ip u32 match ip dport 38472 0xffff flowid 1:2 # Control (SCTP)
    
    sudo tc filter add dev lo parent 1:0 protocol ip u32 match ip sport 8060 0xffff flowid 1:2 # DRQL information from CU to DU 
    sudo tc filter add dev lo parent 1:0 protocol ip u32 match ip dport 8060 0xffff flowid 1:2 # DRQL information from DU to CU

    # FlexRIC - DU
    sudo tc filter add dev lo parent 1:0 protocol ip u32 match ip sport $DU 0xffff flowid 1:2 # DRQL information from DU to Near-RT RIC
    sudo tc filter add dev lo parent 1:0 protocol ip u32 match ip dport $DU 0xffff flowid 1:2 # DRQL information from Near-RT RIC to DU
fi
