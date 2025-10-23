import sys

if len(sys.argv) < 3:
    exit("python3 ML/train.py <dataset file> [actual|limit] (to read and write ~/reframed_dataset_<dataset file>/")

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
from tensorflow.keras.models import load_model
from keras_tuner import BayesianOptimization

# tensorflow.keras.utils.disable_interactive_logging()
from tensorflow import keras
from keras_tuner.tuners import RandomSearch
import joblib

clone = True

df = read_csv(f'~/reframed_dataset_{sys.argv[1]}.csv')

# Drop the time columns
df.drop([column for column in df.columns if 't_ms' in column], axis=1, inplace=True) # Drop the time column


if sys.argv[2] == 'limit':
    df.drop([column for column in df.columns if 'rlc_drql_actual_size(t)' in column], axis=1, inplace=True) # Drop the time column    
    df.drop([column for column in df.columns if 'rlc_drql_actual_size(t+' in column], axis=1, inplace=True) # Drop the time column    
    scaler_information = {
        "shape": df.shape[1],
        "inverse_transform_indices": [df.columns.get_loc(column) for column in df.columns if 'drql_limit(t)' in column or 'drql_limit(t+' in column]
    }
elif sys.argv[2] == 'actual':
    df.drop([column for column in df.columns if 'rlc_drql_limit(t)' in column], axis=1, inplace=True) # Drop the time column    
    df.drop([column for column in df.columns if 'rlc_drql_limit(t+' in column], axis=1, inplace=True) # Drop the time column 
    scaler_information = {
        "shape": df.shape[1],
        "inverse_transform_indices": [df.columns.get_loc(column) for column in df.columns if 'drql_actual_size(t)' in column or 'drql_actual_size(t+' in column]
    }
elif sys.argv[2] == 'old':
    df.drop([column for column in df.columns if 'rlc_drql_actual_size' not in column], axis=1, inplace=True) # Drop the time column    
 
output_columns = [column for column in df.columns if 't-' not in column]

scaler = MinMaxScaler(feature_range=(0, 1))
values = scaler.fit_transform(df.values)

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


gap = int(df.columns[df.columns.get_loc([column for column in df.columns if '(t)' in column][0]) - 1].split('-')[1].split(')')[0]) - 1
gap = gap + int([column for column in df.columns if '(t-' in column and 'mac' in column][-1].split('t-')[1][:-1]) - gap -1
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

model = load_model(f'ML/models/model_{sys.argv[1]}_{sys.argv[2]}.keras')
if clone:
    model = tf.keras.models.clone_model(model)
model.compile(optimizer='adam', loss='mse', metrics=['mae'])

early_stopping = EarlyStopping(monitor='val_mae', patience=5, restore_best_weights=True)
model.fit(X_train, Y_train, epochs=25, batch_size=16, validation_data=(X_test, Y_test), callbacks=[early_stopping])


predictions = model.predict(X_test)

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
        

for i in range(len(Y_test)):
    for j in range(len(Y_test[i])):
        index = scaler.data_max_.shape[0] - Y_test.shape[1] + j
        if not scaler.data_max_[index] - scaler.data_min_[index]:
            Y_test[i][j] = 0.0
        else:
            scaled_value = (Y_test[i][j] * (scaler.data_max_[index] - scaler.data_min_[index])) + scaler.data_min_[index]
            if scaled_value < 0:
                Y_test[i][j] = 1.0
            else:
                Y_test[i][j] = scaled_value


predictions = np.round(predictions)


predictions = predictions.flatten()
Y_test = Y_test.flatten()

plt.figure(figsize=(10, 5))
plt.plot(Y_test, label=f'Actual {sys.argv[2]}', marker='o', color='blue')
plt.plot(predictions, label=f'Predicted {sys.argv[2]}', marker='x', color='red')
plt.title(f'Comparison of Actual and Predicted Values in {sys.argv[2]}')
plt.xlabel('Sample Index')
plt.ylabel('Value')
plt.legend()

# Save the figure
plt.savefig(f'predictions_vs_real_{sys.argv[2]}_test.png', format='png', dpi=300)
plt.close()

predictions = model.predict(X_train)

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
        

for i in range(len(Y_train)):
    for j in range(len(Y_train[i])):
        index = scaler.data_max_.shape[0] - Y_train.shape[1] + j
        if not scaler.data_max_[index] - scaler.data_min_[index]:
            Y_train[i][j] = 0.0
        else:
            scaled_value = (Y_train[i][j] * (scaler.data_max_[index] - scaler.data_min_[index])) + scaler.data_min_[index]
            if scaled_value < 0:
                Y_train[i][j] = 1.0
            else:
                Y_train[i][j] = scaled_value



predictions = np.round(predictions)


predictions = predictions.flatten()
Y_train = Y_train.flatten()

plt.figure(figsize=(10, 5))
plt.plot(Y_train, label=f'Actual {sys.argv[2]}', marker='o', color='blue')
plt.plot(predictions, label=f'Predicted {sys.argv[2]}', marker='x', color='red')
plt.title(f'Comparison of Actual and Predicted Values in {sys.argv[2]}')
plt.xlabel('Sample Index')
plt.ylabel('Value')
plt.legend()

# Save the figure
plt.savefig(f'predictions_vs_real_{sys.argv[2]}_train.png', format='png', dpi=300)
plt.close()


joblib.dump(scaler, f'ML/scalers/scaler_{sys.argv[1]}_{sys.argv[2]}.joblib')
if clone:
    model.save(f'ML/models/model_{sys.argv[1]}_{sys.argv[2]}_clone.keras')
else:
    model.save(f'ML/models/model_{sys.argv[1]}_{sys.argv[2]}.keras')
