import xapp_sdk as ric
import time
import os
import pdb
import ctypes
import csv
from datetime import datetime
import socket
import threading
import time
import json


current_datetime = datetime.now()
datetime_str = current_datetime.strftime("%Y-%m-%d_%H-%M-%S")
os.makedirs(f'ML/dataset/{datetime_str}')

# MAC Dataset
file_name = f"ML/dataset/{datetime_str}/mac_stats.csv"
print(f"Writing MAC stats to: {file_name}")

mac_csv_fd = open(file_name, 'w', newline='')
# Define the fieldnames for the CSV
mac_field_names = [
            't_mac_μs', 'dl_aggr_tbs', 'ul_aggr_tbs', 'dl_aggr_bytes_sdus', 'ul_aggr_bytes_sdus', 
            'dl_curr_tbs', 'ul_curr_tbs', 'dl_sched_rb', 'ul_sched_rb', 'pusch_snr', 
            'pucch_snr', 'dl_bler', 'ul_bler', 'dl_num_harq', 'ul_num_harq', 'rnti', 
            'dl_aggr_prb', 'ul_aggr_prb', 'dl_aggr_sdus', 'ul_aggr_sdus', 'dl_aggr_retx_prb', 
            'ul_aggr_retx_prb', 'bsr', 'frame', 'slot', 'wb_cqi', 'dl_mcs1', 'ul_mcs1', 
            'dl_mcs2', 'ul_mcs2', 'phr', 'dl_harq_1', 'dl_harq_2', 'dl_harq_3', 'dl_harq_4', 
            'dl_harq_5', 'ul_harq_1', 'ul_harq_2', 'ul_harq_3', 'ul_harq_4', 'ul_harq_5']

# Create a CSV writer object
mac_writer = csv.writer(mac_csv_fd)
mac_writer.writerow(mac_field_names)



# RLC Dataset
file_name = f"ML/dataset/{datetime_str}/rlc_stats.csv"
print(f"Writing RLC stats to: {file_name}")

rlc_csv_fd = open(file_name, 'w', newline='')

rlc_field_names = [
    't_rlc_μs', 'txpdu_pkts', 'txpdu_bytes', 'txpdu_wt_ms', 'txpdu_dd_pkts', 'txpdu_dd_bytes', 'txpdu_retx_pkts',
    'txpdu_retx_bytes', 'txpdu_segmented', 'txpdu_status_pkts', 'txpdu_status_bytes', 'txbuf_occ_bytes',
    'txbuf_occ_pkts', 'rxpdu_pkts', 'rxpdu_bytes', 'rxpdu_dup_pkts', 'rxpdu_dup_bytes', 'rxpdu_dd_pkts',
    'rxpdu_dd_bytes', 'rxpdu_ow_pkts', 'rxpdu_ow_bytes', 'rxpdu_status_pkts', 'rxpdu_status_bytes',
    'rxbuf_occ_bytes', 'rxbuf_occ_pkts', 'txsdu_pkts', 'txsdu_bytes', 'txsdu_avg_time_to_tx', 'txsdu_wt_us',
    'rxsdu_pkts', 'rxsdu_bytes', 'rxsdu_dd_pkts', 'rxsdu_dd_bytes', 'rnti', 'mode', 'rbid'
]

# Create a CSV writer object
rlc_writer = csv.writer(rlc_csv_fd)
rlc_writer.writerow(rlc_field_names)


# PDCP Dataset
file_name = f"ML/dataset/{datetime_str}/pdcp_stats.csv"
print(f"Writing PDCP stats to: {file_name}")

pdcp_csv_fd = open(file_name, 'w', newline='')
pdcp_field_names = [
    't_pdcp_μs', 'txpdu_pkts', 'txpdu_bytes', 'txpdu_sn', 'rxpdu_pkts', 'rxpdu_bytes', 'rxpdu_sn',
    'rxpdu_oo_pkts', 'rxpdu_oo_bytes', 'rxpdu_dd_pkts', 'rxpdu_dd_bytes', 'rxpdu_ro_count',
    'txsdu_pkts', 'txsdu_bytes', 'rxsdu_pkts', 'rxsdu_bytes', 'rnti', 'mode', 'rbid'
]

# Create a CSV writer object
pdcp_writer = csv.writer(pdcp_csv_fd)
pdcp_writer.writerow(pdcp_field_names)



# SDAP Dataset
file_name = f"ML/dataset/{datetime_str}/sdap_stats.csv"
print(f"Writing SDAP stats to: {file_name}")

sdap_csv_fd = open(file_name, 'w', newline='')
sdap_field_names = [
    't_sdap_μs', 'length', 'size', 'tx_sdu_bytes', 'tx_pdu_bytes' 
]

# Create a CSV writer object
sdap_writer = csv.writer(sdap_csv_fd)
sdap_writer.writerow(sdap_field_names)

def sdap_report_sm(interval_ms):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client_socket:
        try:
            # Connect to the server
            client_socket.connect(('127.0.0.1', 9000))
            print("Connected to the SDAP server")

            while True:
                
                message = "Hello, SDAP server! Give me your stats."
                client_socket.sendall(message.encode())
                response = client_socket.recv(1024)
                
                json_data = json.loads(response.decode())
                for _, ue_value in json_data.items():
                    for t_sdap, qfi_value in ue_value.items():                        
                        data = [
                            int(float(t_sdap) * 1000) , qfi_value['length'], qfi_value['size'], qfi_value['tx_sdu_bytes'], qfi_value['tx_pdu_bytes'] 
                        ]
                        sdap_writer.writerow(data)
                        sdap_csv_fd.flush()

                # Wait for the next message interval
                time.sleep(interval_ms / 1000)

        except Exception as e:
            print(f"Error: {e}")
            
            

####################
#### MAC INDICATION CALLBACK
####################

#  MACCallback class is defined and derived from C++ class mac_cb
class MACCallback(ric.mac_cb):
    # Define Python class 'constructor'
    def __init__(self):
        # Call C++ base class constructor
        ric.mac_cb.__init__(self)
    # Override C++ method: virtual void handle(swig_mac_ind_msg_t a) = 0;
    def handle(self, ind):
        # Print swig_mac_ind_msg_t
        if len(ind.ue_stats) > 0:
            t_now = time.time_ns() / 1000.0
            t_mac = ind.tstamp / 1.0
            t_diff = t_now - t_mac
            # print('MAC Indication tstamp = ' + str(t_mac) + ' latency = ' + str(t_diff) + ' μs')
            
            for i in ind.ue_stats:
                # Convert pointers to arrays
                dl_harq_ptr = int(i.dl_harq)
                ul_harq_ptr = int(i.ul_harq)
                dl_harq_array = ctypes.cast(dl_harq_ptr, ctypes.POINTER(ctypes.c_uint32))
                ul_harq_array = ctypes.cast(ul_harq_ptr, ctypes.POINTER(ctypes.c_uint32))
                data = [
                    t_mac, i.dl_aggr_tbs, i.ul_aggr_tbs, i.dl_aggr_bytes_sdus, i.ul_aggr_bytes_sdus,
                    i.dl_curr_tbs, i.ul_curr_tbs, i.dl_sched_rb, i.ul_sched_rb, i.pusch_snr,
                    i.pucch_snr, i.dl_bler, i.ul_bler, i.dl_num_harq, i.ul_num_harq, i.rnti,
                    i.dl_aggr_prb, i.ul_aggr_prb, i.dl_aggr_sdus, i.ul_aggr_sdus,
                    i.dl_aggr_retx_prb, i.ul_aggr_retx_prb, i.bsr, i.frame, i.slot,
                    i.wb_cqi, i.dl_mcs1, i.ul_mcs1, i.dl_mcs2, i.ul_mcs2, i.phr,
                    dl_harq_array[0], dl_harq_array[1], dl_harq_array[2], dl_harq_array[3], dl_harq_array[4],
                    ul_harq_array[0], ul_harq_array[1], ul_harq_array[2], ul_harq_array[3], ul_harq_array[4]
                ]
                mac_writer.writerow(data)
                mac_csv_fd.flush()
                
####################
#### RLC INDICATION CALLBACK
####################

class RLCCallback(ric.rlc_cb):
    # Define Python class 'constructor'
    def __init__(self):
        # Call C++ base class constructor
        ric.rlc_cb.__init__(self)
    # Override C++ method: virtual void handle(swig_rlc_ind_msg_t a) = 0;
    def handle(self, ind):
        # Print swig_rlc_ind_msg_t
        if len(ind.rb_stats) > 0:
            t_now = time.time_ns() / 1000.0
            t_rlc = ind.tstamp / 1.0
            t_diff = t_now - t_rlc
            # print('RLC Indication tstamp = ' + str(ind.tstamp) + ' latency = ' + str(t_diff) + ' μs')
            
            for i in ind.rb_stats:
                data = [
                    t_rlc, i.txpdu_pkts, i.txpdu_bytes, i.txpdu_wt_ms, i.txpdu_dd_pkts, i.txpdu_dd_bytes, i.txpdu_retx_pkts,
                    i.txpdu_retx_bytes, i.txpdu_segmented, i.txpdu_status_pkts, i.txpdu_status_bytes, i.txbuf_occ_bytes,
                    i.txbuf_occ_pkts, i.rxpdu_pkts, i.rxpdu_bytes, i.rxpdu_dup_pkts, i.rxpdu_dup_bytes, i.rxpdu_dd_pkts,
                    i.rxpdu_dd_bytes, i.rxpdu_ow_pkts, i.rxpdu_ow_bytes, i.rxpdu_status_pkts, i.rxpdu_status_bytes,
                    i.rxbuf_occ_bytes, i.rxbuf_occ_pkts, i.txsdu_pkts, i.txsdu_bytes, i.txsdu_avg_time_to_tx, i.txsdu_wt_us,
                    i.rxsdu_pkts, i.rxsdu_bytes, i.rxsdu_dd_pkts, i.rxsdu_dd_bytes, i.rnti, i.mode, i.rbid
                ]
                rlc_writer.writerow(data)
                rlc_csv_fd.flush()
                
####################
#### PDCP INDICATION CALLBACK
####################

class PDCPCallback(ric.pdcp_cb):
    # Define Python class 'constructor'
    def __init__(self):
        # Call C++ base class constructor
        ric.pdcp_cb.__init__(self)
   # Override C++ method: virtual void handle(swig_pdcp_ind_msg_t a) = 0;
    def handle(self, ind):
        # Print swig_pdcp_ind_msg_t
        if len(ind.rb_stats) > 0:
            t_now = time.time_ns() / 1000.0
            t_pdcp = ind.tstamp / 1.0
            t_diff = t_now - t_pdcp
            # print('PDCP Indication tstamp = ' + str(ind.tstamp) + ' latency = ' + str(t_diff) + ' μs')
            
            for i in ind.rb_stats:
                data = [
                    t_pdcp, i.txpdu_pkts, i.txpdu_bytes, i.txpdu_sn, i.rxpdu_pkts, i.rxpdu_bytes, i.rxpdu_sn,
                    i.rxpdu_oo_pkts, i.rxpdu_oo_bytes, i.rxpdu_dd_pkts, i.rxpdu_dd_bytes, i.rxpdu_ro_count,
                    i.txsdu_pkts, i.txsdu_bytes, i.rxsdu_pkts, i.rxsdu_bytes, i.rnti, i.mode, i.rbid
                ]
                pdcp_writer.writerow(data)
                pdcp_csv_fd.flush()

####################
#### GTP INDICATION CALLBACK
####################

# Create a callback for GTP which derived it from C++ class gtp_cb
class GTPCallback(ric.gtp_cb):
    def __init__(self):
        # Inherit C++ gtp_cb class
        ric.gtp_cb.__init__(self)
    # Create an override C++ method 
    def handle(self, ind):
        if len(ind.gtp_stats) > 0:
            t_now = time.time_ns() / 1000.0
            t_gtp = ind.tstamp / 1.0
            t_diff = t_now - t_gtp
            # print('GTP Indication tstamp = ' + str(ind.tstamp) + ' diff = ' + str(t_diff) + ' μs')


####################
####  GENERAL 
####################

ric.init()

conn = ric.conn_e2_nodes()
assert(len(conn) > 0)
for i in range(0, len(conn)):
    print("Global E2 Node [" + str(i) + "]: PLMN MCC = " + str(conn[i].id.plmn.mcc))
    print("Global E2 Node [" + str(i) + "]: PLMN MNC = " + str(conn[i].id.plmn.mnc))



####################
#### SDAP INDICATION
####################
sdap_interval_ms = 1
send_thread = threading.Thread(target=sdap_report_sm, args=(sdap_interval_ms,))
send_thread.start()

####################
#### MAC INDICATION
####################

mac_hndlr = []
for i in range(0, len(conn)):
    mac_cb = MACCallback()
    hndlr = ric.report_mac_sm(conn[i].id, ric.Interval_ms_1, mac_cb)
    mac_hndlr.append(hndlr)     
    time.sleep(1)

####################
#### RLC INDICATION
####################

rlc_hndlr = []
for i in range(0, len(conn)):
    rlc_cb = RLCCallback()
    hndlr = ric.report_rlc_sm(conn[i].id, ric.Interval_ms_1, rlc_cb)
    rlc_hndlr.append(hndlr) 
    time.sleep(1)

####################
#### PDCP INDICATION
####################

pdcp_hndlr = []
for i in range(0, len(conn)):
    pdcp_cb = PDCPCallback()
    hndlr = ric.report_pdcp_sm(conn[i].id, ric.Interval_ms_1, pdcp_cb)
    pdcp_hndlr.append(hndlr) 
    time.sleep(1)

####################
#### GTP INDICATION
####################

gtp_hndlr = []
for i in range(0, len(conn)):
    gtp_cb = GTPCallback()
    hndlr = ric.report_gtp_sm(conn[i].id, ric.Interval_ms_1, gtp_cb)
    gtp_hndlr.append(hndlr)
    time.sleep(1)


time.sleep(1000000)

### End

for i in range(0, len(mac_hndlr)):
    ric.rm_report_mac_sm(mac_hndlr[i])

for i in range(0, len(rlc_hndlr)):
    ric.rm_report_rlc_sm(rlc_hndlr[i])

for i in range(0, len(pdcp_hndlr)):
    ric.rm_report_pdcp_sm(pdcp_hndlr[i])

for i in range(0, len(gtp_hndlr)):
    ric.rm_report_gtp_sm(gtp_hndlr[i])






# Avoid deadlock. ToDo revise architecture 
while ric.try_stop == 0:
    time.sleep(1)

print("Test finished")
