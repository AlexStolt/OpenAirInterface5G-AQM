# Call this file after ML/preprocess.py
import sys

if len(sys.argv) < 3:
    exit("python3 ML/train.py <dataset file> [gaussian|linear] [actual|relative] <n_features> [difference|no-difference] (to read and write ~/reframed_dataset_<dataset file>/")

import os
import json
from pandas import read_csv
import joblib
from sklearn.model_selection import train_test_split
import matplotlib.pyplot as plt
from keras.models import Sequential
from keras.layers import LSTM, Dense, Dropout, Input
from numpy import concatenate
from tensorflow.python.client import device_lib
import tensorflow as tf
from sklearn.preprocessing import MinMaxScaler
import numpy as np
from math import sqrt
from sklearn.metrics import mean_squared_error
from sklearn.metrics import mean_absolute_error
from sklearn.metrics import r2_score
from sklearn.metrics import explained_variance_score
from sklearn.metrics import median_absolute_error
import time
import gc
from tensorflow.keras.callbacks import EarlyStopping

from keras_tuner import BayesianOptimization

# tensorflow.keras.utils.disable_interactive_logging()
from tensorflow import keras
from keras_tuner.tuners import RandomSearch
import joblib


def write_list_to_file(lst, file_path):
    if os.path.exists(file_path):
        # If it exists, remove it
        os.remove(file_path)
    with open(file_path, 'a+') as f:
        f.write('NRMSE' + '\n')

        for item in lst:
            f.write(str(item) + '\n')

def evaluate_predictions(name, predictions, actual):
    for i in range(len(predictions)):
        for j in range(len(predictions[i])):
            index = scaler.data_max_.shape[0] - predictions.shape[1] + j
            if not scaler.data_max_[index] - scaler.data_min_[index]:
                predictions[i][j] = 0.0
            else:
                scaled_value = (predictions[i][j] * (scaler.data_max_[index] - scaler.data_min_[index])) + scaler.data_min_[index]
                if scaled_value < 0:
                    predictions[i][j] = 1.0
                else:
                    predictions[i][j] = scaled_value
            

    for i in range(len(actual)):
        for j in range(len(actual[i])):
            index = scaler.data_max_.shape[0] - actual.shape[1] + j
            if not scaler.data_max_[index] - scaler.data_min_[index]:
                actual[i][j] = 0.0
            else:
                scaled_value = (actual[i][j] * (scaler.data_max_[index] - scaler.data_min_[index])) + scaler.data_min_[index]
                if scaled_value < 0:
                    actual[i][j] = 1.0
                else:
                    actual[i][j] = scaled_value


    predictions = np.round(predictions)
    

    plt.plot(predictions.flatten(), linestyle='-', label=f'Predicted', color='blue')
    plt.plot(actual.flatten(), linestyle='-', label=f'Actual', color='red')
    plt.title('Actual vs Predictions')
    plt.xlabel('Sample')
    plt.ylabel('Actual Size')
    plt.legend()

    # Adjust layout
    plt.savefig(f'images/actual_vs_predictions_{sys.argv[1]}_{sys.argv[2]}_{sys.argv[3]}_{name}.png', format='png', dpi=300)
    plt.close()


    nrmses = []
    for i in range(predictions.shape[1]):
        pred_column = predictions[:, i]
        true_column = actual[:, i]

        rmse = np.sqrt(mean_squared_error(true_column, pred_column))
      
        # Append to lists
        nrmses.append(rmse / (np.max(true_column) - np.min(true_column)))


    # Plotting
    plt.figure(figsize=(10, 5))

    # RMSE
    plt.plot(nrmses, marker='o', linestyle='-')
    plt.title('Test RMSE per Column')
    plt.xlabel('Column Index')
    plt.ylabel('NRMSE')


    # Adjust layout
    plt.savefig(f'images/model_evaluation_{sys.argv[2]}_{name}.png', format='png', dpi=300)
    plt.close()

    write_list_to_file(nrmses, f'{sys.argv[1]}_{sys.argv[2]}_{name}.csv')


def mean_absolute_percentage_error(y_true, y_pred):
    y_true, y_pred = np.array(y_true), np.array(y_pred)
    non_zero = y_true != 0  # Create a mask for non-zero entries to avoid division by zero

    # Ensure the mask and division are applied correctly across the desired axis
    # For 2D arrays where predictions correspond to rows
    if np.any(non_zero):
        # Compute MAPE only where y_true is non-zero
        mape = np.mean(np.abs((y_true[non_zero] - y_pred[non_zero]) / y_true[non_zero])) * 100
    else:
        mape = np.inf  # If all values are zero, MAPE is not defined

    return mape


def build_model(hp):
    model = keras.Sequential()
    model.add(keras.layers.Input(shape=(X_train.shape[1], X_train.shape[2])))
    
    # LSTM layers
    for i in range(hp.Int('num_lstm_layers', 1, 5)):  # Let's say we want between 1 and 3 LSTM layers
        model.add(keras.layers.LSTM(
            units=hp.Int(f'lstm_units_{i}', min_value=32, max_value=512, step=32),
            return_sequences=True if i < hp.get('num_lstm_layers') - 1 else False  # Only the last LSTM layer has return_sequences=False
        ))
    
    # Dropout after LSTM layers
    model.add(keras.layers.Dropout(rate=hp.Float('lstm_dropout', min_value=0.0, max_value=0.5, step=0.05)))
    
    # Dense layers
    for i in range(hp.Int('num_dense_layers', 1, 5)):  # Let's say we want between 1 and 3 Dense layers
        model.add(keras.layers.Dense(
            units=hp.Int(f'dense_units_{i}', min_value=32, max_value=512, step=32),
            activation='relu'
        ))
        model.add(keras.layers.Dropout(rate=hp.Float(f'dense_dropout_{i}', min_value=0.0, max_value=0.5, step=0.05)))
    
    # Output layer
    model.add(keras.layers.Dense(Y_train.shape[1]))
    
    model.compile(optimizer=keras.optimizers.Adam(
        hp.Float('learning_rate', min_value=1e-4, max_value=1e-2, sampling='LOG')),
        loss='mse',  # Assuming a regression problem. Adjust as needed.
        metrics=['mae'])  # Adjust the metric as needed.

    return model



if sys.argv[4] == 'difference':
    df = read_csv(f'~/reframed_dataset_{sys.argv[1]}_{sys.argv[2]}_{sys.argv[3]}_difference.csv', engine='c')
elif sys.argv[4] == 'no-difference':
    df = read_csv(f'~/reframed_dataset_{sys.argv[1]}_{sys.argv[2]}_{sys.argv[3]}_no_difference.csv', engine='c')


print(df.head())

# Drop the time columns
print("Dropping the time columns...")
df.drop([column for column in df.columns if 't_ms' in column], axis=1, inplace=True) # Drop the time column

gap_column = 'mac'
if sys.argv[5] == 'limit':
    df.drop([column for column in df.columns if 'rlc_drql_actual_size(t)' in column], axis=1, inplace=True) # Drop the time column    
    df.drop([column for column in df.columns if 'rlc_drql_actual_size(t+' in column], axis=1, inplace=True) # Drop the time column    
elif sys.argv[5] == 'actual':
    df.drop([column for column in df.columns if 'rlc_drql_limit(t)' in column], axis=1, inplace=True) # Drop the time column    
    df.drop([column for column in df.columns if 'rlc_drql_limit(t+' in column], axis=1, inplace=True) # Drop the time column 
elif sys.argv[5] == 'old':
    df.drop([column for column in df.columns if 'rlc_drql_actual_size' not in column], axis=1, inplace=True) # Drop the time column    
    gap_column = 'rlc'
else:
    exit()
    

output_columns = [column for column in df.columns if 't-' not in column]

scaler = MinMaxScaler(feature_range=(0, 1))
values = scaler.fit_transform(df.values)
print(df.head())

print(len(output_columns))
X = values[:, :-len(output_columns)]
Y = values[:, -len(output_columns):]

mask = np.any(Y != Y[:, [0]], axis=1)
X = X[mask]
Y = Y[mask]

X_train, X_test, Y_train, Y_test = train_test_split(X, Y, test_size=0.33, random_state=42, shuffle=False)
print("--- X_train shape:", X_train.shape)
print("--- X_test shape:", X_test.shape)
print("--- Y_train shape:", Y_train.shape)
print("--- Y_test shape:", Y_test.shape)
print(df.columns[0])
gap = int(df.columns[df.columns.get_loc([column for column in df.columns if '(t)' in column][0]) - 1].split('-')[1].split(')')[0]) - 1
gap = gap + int([column for column in df.columns if '(t-' in column and gap_column in column][-1].split('t-')[1][:-1]) - gap -1
lag = abs(int(df.columns[0].split('-')[1].split(')')[0])) - gap
print(f'Detected Gap {gap} and Lag {lag}')

del df
gc.collect()

X_train = X_train.reshape((X_train.shape[0], lag, int(X_train.shape[1] / lag)))
X_test = X_test.reshape((X_test.shape[0], lag, int(X_test.shape[1] / lag)))
print("+++ X_train shape:", X_train.shape)
print("+++ X_test shape:", X_test.shape)
print("+++ Y_train shape:", Y_train.shape)
print("+++ Y_test shape:", Y_test.shape)

tuner = BayesianOptimization(
    build_model,
    objective='val_mae',
    max_trials=2,
    executions_per_trial=1,
    directory=f'ML/tuner-logs',
    project_name=f'{sys.argv[1]}_{sys.argv[2]}__{sys.argv[3]}_{sys.argv[5]}'
)

print('Start Searching Hyperparameters')
tuner.search(X_train, Y_train, epochs=2, validation_data=(X_test, Y_test), batch_size=16) 

best_hps = tuner.get_best_hyperparameters(num_trials=1)[0]

model = tuner.hypermodel.build(best_hps)
early_stopping = EarlyStopping(monitor='val_mae', patience=5, restore_best_weights=True)
model.fit(X_train, Y_train, epochs=10, batch_size=16, validation_data=(X_test, Y_test), callbacks=[early_stopping])

predictions = model.predict(X_test)
evaluate_predictions(name=f'test_{gap}_{lag}', predictions=predictions, actual=Y_test)


predictions = model.predict(X_train)
evaluate_predictions(name=f'train_{gap}_{lag}', predictions=predictions, actual=Y_train)


joblib.dump(scaler, f'ML/scalers/scaler_{sys.argv[1]}_{sys.argv[2]}_{sys.argv[3]}_{sys.argv[5]}.joblib')
model.save(f'ML/models/model_{sys.argv[1]}_{sys.argv[2]}_{sys.argv[3]}_{sys.argv[5]}.keras')

