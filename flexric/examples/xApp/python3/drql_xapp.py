import xapp_sdk as ric
import time
import os
import pdb
from threading import Thread, Lock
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
import redis
import subprocess
import sys

subprocess.run(['redis-cli', '-h', '10.64.44.47', 'FLUSHALL']) 

if len(sys.argv) > 1:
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



DU = 0
CU = 1

####################
####  GENERAL 
####################
ric.init()

connections = ric.conn_e2_nodes()
assert(len(connections) > 0)
for i in range(0, len(connections)):
  print("Global E2 Node [" + str(i) + "]: PLMN MCC = " + str(connections[i].id.plmn.mcc))
  print("Global E2 Node [" + str(i) + "]: PLMN MNC = " + str(connections[i].id.plmn.mnc))



node_statistics_mac_mutex = Lock()
node_statistics_rlc_mutex = Lock()
node_statistics_pdcp_mutex = Lock()
node_statistics_sdap_mutex = Lock()

node_statistics = {
  "model_input_shape": 60, # Should load the model to check its input
  "content": {
    "mac": [],
    "rlc": [],
    "pdcp": [],
    "sdap": []
  }
}

# These indices of KPM values are aggregated (specified at ML/<dataset>/aggregated-columns.json)
kpm_indices = {
  'mac': [0,1,8,9,10,11,12,17,18,19,20,21,22],
  'rlc': [0,1,2,5,7,10],
  'pdcp': [0,1,2,3],
  'sdap': [1,2]
}


def shift(layer='mac', data=None):
  for i in data:
    print('Data with time', len(i), layer)
  
  # Sort the list by the first element of each sublist
  data.sort(key=lambda x: x[0])

  # Remove the first element from each sublist
  data = [x[1:] for x in data]


  for i in data:
    print('Data no time', len(i), layer)
  
  indices = kpm_indices[layer]
  
  # Prepare a new list to store the modified lists
  modified_data = []
  for i in range(1, len(data)):
    previous = data[i - 1]
    current = data[i]
    modified_row = current[:]  # Copy current row
    print('Modified Row', len(modified_row))
    # Calculate differences only for selected columns
    print(modified_row)
    for index in indices:
      print(current[index], previous[index])
      modified_row[index] = current[index] - previous[index]
    modified_data.append(modified_row)

  print(layer, len(modified_data), len(modified_data[-1]))
  
  return modified_data

# Forward statistics to the GPU node for inference 
# and control
def proxy_and_control():
  print("Started proxy_and_control_thread()")
  
  remote_redis_client = redis.Redis(host='10.64.44.48', port=6379, db=0)
  local_redis_client = redis.Redis(host='10.64.44.47', port=6379, db=0)
  
  ric_to_cu_fd = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
  ric_to_cu_fd.connect(('127.0.0.1', 9010))
  
  while True:    
    # MAC
    node_statistics_mac_mutex.acquire()
    if len(node_statistics["content"]["mac"]) < node_statistics["model_input_shape"] + 1:
      node_statistics_mac_mutex.release()
      continue
    node_statistics_mac_mutex.release()
    
    # RLC
    node_statistics_rlc_mutex.acquire()
    if len(node_statistics["content"]["rlc"]) < node_statistics["model_input_shape"] + 1:
      node_statistics_rlc_mutex.release()
      continue
    node_statistics_rlc_mutex.release()

    # PDCP
    node_statistics_pdcp_mutex.acquire()
    if len(node_statistics["content"]["pdcp"]) < node_statistics["model_input_shape"] + 1:
      node_statistics_pdcp_mutex.release()
      continue
    node_statistics_pdcp_mutex.release()

    # SDAP
    node_statistics_sdap_mutex.acquire()
    if len(node_statistics["content"]["sdap"]) < node_statistics["model_input_shape"] + 1:
      node_statistics_sdap_mutex.release()
      continue
    node_statistics_sdap_mutex.release()


    # MAC
    node_statistics_mac_mutex.acquire()

    node_statistics["content"]["mac"] = node_statistics["content"]["mac"][-node_statistics["model_input_shape"] - 1:]
    mac = shift(layer='mac', data=node_statistics["content"]["mac"][:])
    node_statistics_mac_mutex.release()
    
    # RLC
    node_statistics_rlc_mutex.acquire()
    node_statistics["content"]["rlc"] = node_statistics["content"]["rlc"][-node_statistics["model_input_shape"] - 1:]
    rlc = shift(layer='rlc', data=node_statistics["content"]["rlc"][:])
    node_statistics_rlc_mutex.release()
    
    # PDCP
    node_statistics_pdcp_mutex.acquire()
    node_statistics["content"]["pdcp"] = node_statistics["content"]["pdcp"][-node_statistics["model_input_shape"] - 1:]
    pdcp = shift(layer='pdcp', data=node_statistics["content"]["pdcp"][:])
    node_statistics_pdcp_mutex.release()
    
    # SDAP
    node_statistics_sdap_mutex.acquire()
    node_statistics["content"]["sdap"] = node_statistics["content"]["sdap"][-node_statistics["model_input_shape"] - 1:]
    sdap = shift(layer='sdap', data=node_statistics["content"]["sdap"][:])
    node_statistics_sdap_mutex.release()

    print(len(mac[-node_statistics["model_input_shape"]:]), len(rlc[-node_statistics["model_input_shape"]:]), len(pdcp[-node_statistics["model_input_shape"]:]), len(sdap[-node_statistics["model_input_shape"]:]), node_statistics["model_input_shape"])
    data = json.dumps({
      "mac": mac[-node_statistics["model_input_shape"]:], 
      "rlc": rlc[-node_statistics["model_input_shape"]:],
      "pdcp": pdcp[-node_statistics["model_input_shape"]:],
      "sdap": sdap[-node_statistics["model_input_shape"]:]
    }).encode('utf-8')
    
    remote_redis_client.set('near-rt-ric-data', data)
    remote_redis_client.set('near-rt-ric-sequence', int(remote_redis_client.get('near-rt-ric-sequence') or 0) + 1)
    print("Data Sent to GPU...")

    # Notify the CU that the predictions are available
    # This section of the code acts as a lock to synchronize sending stats to the GPU while
    # dissecting predictions on CU. 
    # We replace the 
    current_actual_sn = -1
    while True:  
      actual_response_sn = local_redis_client.get('gpu-sequence-actual')
      if not actual_response_sn:
        continue
      
      actual_response_sn = int(actual_response_sn)
      
      if actual_response_sn != current_actual_sn:
        
        tx_actual_size_prediction = json.loads(local_redis_client.get('gpu-data-actual'))
                
        # Send the data to CU via TCP Socket
        actual_part = str(len(tx_actual_size_prediction)) + ',' + ','.join(map(str, tx_actual_size_prediction))
        ric_to_cu_fd.sendall(actual_part.encode('utf-8'))
        print("Buffer Sent to CU...")
        
        acknowledgment = ric_to_cu_fd.recv(1024).decode('utf-8')
        print("Acknowledgment received from CU:", acknowledgment)
        if acknowledgment != 'ACK':
          continue
        
        current_actual_sn = actual_response_sn
        break
    
####################
#### MAC INDICATION CALLBACK
####################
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
      
      for i in ind.ue_stats:
        # Convert pointers to arrays
        dl_harq_ptr = int(i.dl_harq)
        ul_harq_ptr = int(i.ul_harq)
        dl_harq_array = ctypes.cast(dl_harq_ptr, ctypes.POINTER(ctypes.c_uint32))
        ul_harq_array = ctypes.cast(ul_harq_ptr, ctypes.POINTER(ctypes.c_uint32))
       
        data = [
          t_mac, i.dl_aggr_tbs, i.ul_aggr_tbs, i.dl_curr_tbs, i.dl_sched_rb, i.pusch_snr, 
          i.pucch_snr, i.dl_bler, i.ul_bler, i.dl_aggr_prb, i.ul_aggr_prb, i.dl_aggr_sdus, 
          i.ul_aggr_sdus, i.dl_aggr_retx_prb, i.bsr, i.frame, i.slot, i.dl_mcs1, dl_harq_array[0], 
          dl_harq_array[1], dl_harq_array[2], dl_harq_array[3], dl_harq_array[4], ul_harq_array[0]
        ]
        
        node_statistics_mac_mutex.acquire()
        # print('Appending to MAC')
        node_statistics["content"]["mac"].append(data)
        node_statistics_mac_mutex.release()
        
        if len(sys.argv) < 2:
          continue
         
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
  # Define Python class constructor'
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
        drql_limit =  i.txpdu_status_bytes
        drql_actual_size = i.txbuf_occ_bytes
        drql_actual_size = drql_limit - drql_actual_size
        
        data = [
          t_rlc, i.txpdu_bytes, i.txpdu_retx_bytes, i.txpdu_segmented, drql_limit, 
          drql_actual_size, i.rxpdu_bytes, i.rxbuf_occ_bytes, i.txsdu_bytes, i.txsdu_avg_time_to_tx, i.txsdu_wt_us, i.rxsdu_bytes
        ] # FIX THIS rxbuf_occ_bytes - txpdu_status_bytes ???
        
        node_statistics_rlc_mutex.acquire()
        # print('Appending to RLC')
        node_statistics["content"]["rlc"].append(data)
        node_statistics_rlc_mutex.release()
        
        if len(sys.argv) < 2:
          continue
        
        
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
      
      for i in ind.rb_stats:
        data = [
          t_pdcp, i.txpdu_bytes, i.rxpdu_bytes, i.txsdu_bytes, i.rxsdu_bytes
        ]
        
        node_statistics_pdcp_mutex.acquire()
        # print('Appending to PDCP')
        node_statistics["content"]["pdcp"].append(data)
        node_statistics_pdcp_mutex.release()
        
        if len(sys.argv) < 2:
          continue
        
        data = [
          t_pdcp, i.txpdu_pkts, i.txpdu_bytes, i.txpdu_sn, i.rxpdu_pkts, i.rxpdu_bytes, i.rxpdu_sn,
          i.rxpdu_oo_pkts, i.rxpdu_oo_bytes, i.rxpdu_dd_pkts, i.rxpdu_dd_bytes, i.rxpdu_ro_count,
          i.txsdu_pkts, i.txsdu_bytes, i.rxsdu_pkts, i.rxsdu_bytes, i.rnti, i.mode, i.rbid
        ]
        pdcp_writer.writerow(data)
        pdcp_csv_fd.flush()

####################
#### SDAP INDICATION CALLBACK
####################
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
        
        data = json.loads(response.decode())
        for _, ue_value in data.items():
          for t_sdap, qfi_value in ue_value.items():  
            data = [
              int(float(t_sdap) * 1000), qfi_value['size'], qfi_value['tx_sdu_bytes'], qfi_value['tx_pdu_bytes']
            ]
            
            node_statistics_sdap_mutex.acquire()
            # print('Appending to SDAP')
            node_statistics["content"]["sdap"].append(data)
            node_statistics_sdap_mutex.release()

            if len(sys.argv) < 2:
              continue
        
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
#### MAC INDICATION
####################
mac_hndlr = []
mac_cb = MACCallback()
hndlr = ric.report_mac_sm(connections[DU].id, ric.Interval_ms_1, mac_cb)
mac_hndlr.append(hndlr) 
time.sleep(1)

####################
#### RLC INDICATION
####################
rlc_hndlr = []
rlc_cb = RLCCallback()
hndlr = ric.report_rlc_sm(connections[DU].id, ric.Interval_ms_1, rlc_cb)
rlc_hndlr.append(hndlr) 
time.sleep(1)

####################
#### PDCP INDICATION
####################
pdcp_hndlr = []
pdcp_cb = PDCPCallback()
hndlr = ric.report_pdcp_sm(connections[CU].id, ric.Interval_ms_1, pdcp_cb)
pdcp_hndlr.append(hndlr) 
time.sleep(1)

####################
#### SDAP INDICATION
####################
sdap_interval_ms = 1
sdap_report_sm_thread = threading.Thread(target=sdap_report_sm, args=(sdap_interval_ms,))
sdap_report_sm_thread.start()


proxy_and_control_thread = threading.Thread(target=proxy_and_control, args=())
proxy_and_control_thread.start()




time.sleep(1000000)

for i in range(0, len(mac_hndlr)):
    ric.rm_report_mac_sm(mac_hndlr[i])

for i in range(0, len(rlc_hndlr)):
    ric.rm_report_rlc_sm(rlc_hndlr[i])

for i in range(0, len(pdcp_hndlr)):
    ric.rm_report_pdcp_sm(pdcp_hndlr[i])

# Avoid deadlock. ToDo revise architecture 
while ric.try_stop == 0:
    time.sleep(1)
