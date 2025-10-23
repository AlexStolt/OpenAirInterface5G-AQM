import pandas as pd
import sys
import numpy as np
import time
import sys
import time
import math
import matplotlib.pyplot as plt
import json

def linear_interpolate(a, b, n):
    step = (b - a) / n
    return [a + i * step for i in range(n)][1:]


if len(sys.argv) < 4:
    exit("python3 ML/create_network_wide_dataset.py <dataset directory> [relative|actual] [difference|no-difference](to read and write ML/dataset/<dataset directory>/")


mac_columns = ['t_mac_μs', 'dl_aggr_tbs', 'ul_aggr_tbs', 'dl_curr_tbs', 'dl_sched_rb', 'pusch_snr', 'pucch_snr', 'dl_bler', 'ul_bler', 'dl_aggr_prb', 'ul_aggr_prb', 'dl_aggr_sdus', 'ul_aggr_sdus', 'dl_aggr_retx_prb', 'bsr', 'frame', 'slot', 'dl_mcs1', 'dl_harq_1', 'dl_harq_2', 'dl_harq_3', 'dl_harq_4', 'dl_harq_5', 'ul_harq_1']
rlc_columns = ['t_rlc_μs', 'txpdu_bytes', 'txpdu_retx_bytes', 'txpdu_segmented', 'txpdu_status_bytes', 'txbuf_occ_bytes', 'rxpdu_bytes', 'rxbuf_occ_bytes', 'txsdu_bytes', 'txsdu_avg_time_to_tx', 'txsdu_wt_us', 'rxsdu_bytes']
pdcp_columns = ['t_pdcp_μs', 'txpdu_bytes', 'rxpdu_bytes', 'txsdu_bytes', 'rxsdu_bytes']
sdap_columns = ['t_sdap_μs', 'size', 'tx_sdu_bytes', 'tx_pdu_bytes'] 


dfs = {
    'mac_df': pd.read_csv(f'ML/dataset/{sys.argv[1]}/mac_stats.csv', usecols=mac_columns),
    'rlc_df': pd.read_csv(f'ML/dataset/{sys.argv[1]}/rlc_stats.csv', usecols=rlc_columns),
    'pdcp_df': pd.read_csv(f'ML/dataset/{sys.argv[1]}/pdcp_stats.csv', usecols=pdcp_columns),
    'sdap_df': pd.read_csv(f'ML/dataset/{sys.argv[1]}/sdap_stats.csv', usecols=sdap_columns)
}

dfs['rlc_df'].rename(columns={'txbuf_occ_bytes':'drql_actual_size'}, inplace=True)
dfs['rlc_df'].rename(columns={'txpdu_status_bytes':'drql_limit'}, inplace=True)
if sys.argv[3] == 'difference':
    dfs['rlc_df']['drql_actual_size'] = dfs['rlc_df']['drql_limit'] - dfs['rlc_df']['drql_actual_size']

dfs['mac_df'].sort_values('t_mac_μs', inplace=True)
dfs['rlc_df'].sort_values('t_rlc_μs', inplace=True)
dfs['pdcp_df'].sort_values('t_pdcp_μs', inplace=True)
dfs['sdap_df'].sort_values('t_sdap_μs', inplace=True)


if sys.argv[2] != 'actual':
    aggregated_columns = {
        'mac': [],
        'rlc': [],
        'pdcp': [],
        'sdap': []
    }

    non_aggregated_columns = {
        'mac': [],
        'rlc': [],
        'pdcp': [],
        'sdap': []
    }

    for df_name, df in dfs.items():
        for column in df.columns:
            if '_μs' in column:
                continue
            if not (df[column] - df[column].shift(1) < 0).any():
                df[column] = df[column] - df[column].shift(1)
                aggregated_columns[df_name.split("_df")[0]].append(column)
            else: 
                non_aggregated_columns[df_name.split("_df")[0]].append(column)
                

    with open(f'ML/dataset/{sys.argv[1]}/aggregated-columns.json', 'w') as file:
        print('Writing Meta Data to: aggregated-columns.json')
        json.dump(aggregated_columns, file, indent=4)
        
    with open(f'ML/dataset/{sys.argv[1]}/non-aggregated-columns.json', 'w') as file:
        print('Writing Meta Data to: non-aggregated-columns.json')
        json.dump(non_aggregated_columns, file, indent=4)


# Remove non-overlapping values (start and end within the same time frame)
starting_ts = -1
ending_ts = sys.maxsize
for df_name, df in dfs.items():
    df['t_ms'] = df[f't_{df_name.split("_df")[0]}_μs'] / 1e3
    if df['t_ms'].iloc[0] > starting_ts:
        starting_ts = df['t_ms'].iloc[0]
    if df['t_ms'].iloc[-1] < ending_ts:
        ending_ts = df['t_ms'].iloc[-1]
        


# Rename columns to represent their origin in the merged dataset 
for df_name, df in dfs.items():    
    for column in df.columns:
        if column != 't_ms':
            df.rename(columns={column:f'{df_name.split("_df")[0]}_{column}'}, inplace=True)

    # Replace the time column
    df.drop(columns=[column for column in df.columns if 'μs' in column], inplace=True)


    
merged_df = None
for df_name, df in dfs.items():
    # Drop Heading and Tailing Columns
    df.drop(df[df['t_ms'] < starting_ts].index, inplace=True)
    df.drop(df[df['t_ms'] > ending_ts].index, inplace=True)
    
    df['t_ms'] = df['t_ms'] - starting_ts
    df = df.sort_values(by='t_ms')

    df.set_index('t_ms', inplace=True)
    if merged_df is None:
        merged_df = df.copy()
    else:
        merged_df = pd.merge(merged_df, df, left_index=True, right_index=True, how='outer')

merged_df.reset_index(inplace=True)


# Merge datasets based on a window
window = 1 # ms
start = merged_df.index[0]

if (merged_df['t_ms'].diff() > 1).any():

    new_rows = []
    for i in range(merged_df.shape[0] - 1):
        if not i % 100:
            print(f'Interpolation Progress: {round((i / len(merged_df)) * 100, 2)}%')

        current_row = merged_df.iloc[i].to_dict()
        new_rows.append(current_row)

        time_diff = merged_df.iloc[i + 1]['t_ms'] - current_row['t_ms']
        
        if time_diff > window:
            for j in linear_interpolate(0, math.ceil(time_diff), math.ceil(time_diff) + 1):
                empty_row = {column: np.NaN for column in merged_df.columns}
                empty_row['t_ms'] = current_row['t_ms'] + j
                new_rows.append(empty_row)
        
    merged_df = pd.DataFrame(new_rows).reset_index(drop=True)
    

timestamp = 0
# Initialize a list to collect new rows.
new_rows = []

# Pre-compute the length and column names for efficiency.
num_rows, num_columns = merged_df.shape
column_names = merged_df.columns

# Convert the DataFrame to a numpy array for faster row access.
merged_array = merged_df.to_numpy()

for i in range(num_rows):
    if not i % 100:
        print(f'Merging Progress: {round((i / num_rows) * 100, 2)}%')

    # Initialize a row with NaNs.
    row = np.full(num_columns, np.nan)
    
    j = 0
    while i + j < num_rows and merged_array[i + j, column_names.get_loc('t_ms')] - merged_array[i, column_names.get_loc('t_ms')] < window:
        # Vectorized maximum for all columns except 't_ms'
        row[1:] = np.nanmax([merged_array[i + j, 1:], row[1:]], axis=0)
        j += 1

    row[column_names.get_loc('t_ms')] = timestamp
    timestamp += 1
    new_rows.append(row)
    
    i += j - 1

# Convert the list of rows back to a DataFrame.
df = pd.DataFrame(new_rows, columns=column_names)


# Interpolate NaN values
for col in df.columns:
    df[col] = pd.to_numeric(df[col], errors='coerce').astype(float)
df.interpolate(inplace=True)

print(df.head())
print(df.tail())

total_memory_bytes = df.memory_usage(index=True).sum()
print(f'Writing {total_memory_bytes / (2**30)} GiB to Disk (NFS -> NFS)')

if sys.argv[3] == 'difference':
    df.to_csv(f'ML/dataset/{sys.argv[1]}/network_wide_dataset_{sys.argv[2]}_difference.csv', index=False)
if sys.argv[3] == 'no-difference':
    df.to_csv(f'ML/dataset/{sys.argv[1]}/network_wide_dataset_{sys.argv[2]}_no_difference.csv', index=False)
# Now call ML/preprocess.py