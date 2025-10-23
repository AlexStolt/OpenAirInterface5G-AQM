# Called after ML/create_network_wide_dataset.py

import sys
import pandas as pd
from sklearn.preprocessing import MinMaxScaler


if len(sys.argv) < 4:
    exit("python3 ML/preprocess.py <dataset directory> [relative|actual] [difference|no-difference] (to read and write ML/dataset/<dataset directory>/")

n_features = 10 
n_labels = 41
n_gap = 10

if sys.argv[3] == 'difference':
    input_dataset_path = f'ML/dataset/{sys.argv[1]}/network_wide_dataset_{sys.argv[2]}_difference.csv'
    output_dataset_path = f'~/reframed_dataset_{sys.argv[1]}_{sys.argv[2]}_{n_features}_difference.csv'
elif sys.argv[3] == 'no-difference':
    input_dataset_path = f'ML/dataset/{sys.argv[1]}/network_wide_dataset_{sys.argv[2]}_no_difference.csv'
    output_dataset_path = f'~/reframed_dataset_{sys.argv[1]}_{sys.argv[2]}_{n_features}_no_difference.csv'

df = pd.read_csv(input_dataset_path)

from pandas import DataFrame
from pandas import concat


# How to Convert a Time Series to a Supervised Learning Problem in Python: https://machinelearningmastery.com/convert-time-series-supervised-learning-problem-python/
def series_to_supervised(data, column_names=None, n_features=1, n_labels=1, n_gap=0, output_columns=None, dropnan=True):
    n_vars = 1 if isinstance(data, list) else data.shape[1]
    df = pd.DataFrame(data)
    if column_names is not None:
        df.columns = column_names

    columns, names = list(), list()
    debug = 0
    for i in range(n_features, 0, -1):
        du_names = []
        cu_names = []
        print(f'Features:\t{i}/{n_features}')
        for column in df.columns:
            if 'sdap' in column or 'pdcp' in column:
                names += [f'{column}(t-{i + n_labels})'] # Ignore the gap
                cu_names += [column]
            else:
                names += [f'{column}(t-{i + n_gap})']
                du_names += [column]
        du_shifted_df = df[du_names].shift(i + n_gap) 
        cu_shifted_df = df[cu_names].shift(i + n_labels)
        
        columns.append(pd.concat([du_shifted_df, cu_shifted_df], axis=1))  

    for i in range(0, n_labels):
        print(f'Labels:\t\t{i}/{n_labels}')
        columns.append(df.shift(n_gap - i - n_features - 1))
        if i != 0:
            names += [(f'{col}(t+{i})') for col in df.columns]
        else:
            names += [(f'{col}(t)') for col in df.columns]
    
    print('Concating Columns')
    aggregated_df = pd.concat(columns, axis=1)
    aggregated_df.columns = names
    
    # Drop rows containing NaN values (shifted values on head)
    print(aggregated_df.head())
    print('Dropping NaN Rows')
    if dropnan:
        aggregated_df.dropna(inplace=True)
    
    ignore_column_names = []
    for i in range(0, n_labels):
        print(f'Labels:\t\t{i}/{n_labels}')

        # Keeps only the 'rlc_drql_actual_size', 'rlc_drql_limit' columns
        for column in df.columns:
            if column in output_columns:
                continue
            if i != 0:
                ignore_column_names += [(f'{column}(t+{i})')]
            else:
                ignore_column_names += [(f'{column}(t)')]
    
    # Keep the needed columns
    print('Dropping Unwanted Columns')
    aggregated_df.drop(ignore_column_names, axis=1, inplace=True)
    return aggregated_df




df = series_to_supervised(df.values, df.columns.tolist(), n_features=n_features, n_labels=n_labels, n_gap=n_labels + n_gap, output_columns=['rlc_drql_actual_size', 'rlc_drql_limit'])

print(df.head())
print(df.tail())

total_memory_bytes = df.memory_usage(index=True).sum()
print(f'Writing {total_memory_bytes / (2**30)} GiB to Disk (NFS -> Local)')
df.to_csv(output_dataset_path, index=False)




