import sys
if len(sys.argv) < 3:
    exit('python3 ML/inference.py <model_name> <scaler_name>')
import socket
import json
import redis
import numpy as np
from tensorflow.keras.models import load_model
import threading
import joblib
import subprocess
import time
import math

local_redis_client = redis.Redis(host='10.64.44.48', port=6379, db=0)
print("Connected to Local Redis Server")



model_path = f'ML/models/{sys.argv[1]}'
model = load_model(model_path)
print(f"\033[92m+++ Loaded model from {model_path} with input shape {model.input_shape}...\033[0m")


scaler_path = f'ML/scalers/{sys.argv[2]}'
scaler = joblib.load(scaler_path)        
print(f"\033[92m+++ Loaded scaler from {scaler_path}...\033[0m")



subprocess.run(['redis-cli', '-h', '10.64.44.48', 'FLUSHALL']) 


def inference(inference_type='limit', model=None):
    if not model:
        exit('Failed to load model')

    model_shape = (model.input_shape[1], model.input_shape[2])

  
        
    print(f"Loaded Scaler: {scaler_path}")
    
    remote_redis_client = redis.Redis(host='10.64.44.47', port=6379, db=0)
    print("Connected to Remote Redis Server")
    

    current_sequence_number = -1
    while True:
        sequence = local_redis_client.get('near-rt-ric-sequence')
        if not sequence:
            continue
        sequence = int(sequence)
        if current_sequence_number != sequence:
            data = local_redis_client.get('near-rt-ric-data')
            if not data:
                continue     
            data = json.loads(data.decode('utf-8'))

            array = []
            for ts in range(model_shape[0]):
                for key in data.keys():
                    array = array + data[key][ts]
            
            array = np.array(array, dtype=np.float64)
            
            # Scale the data to 0-1 range
            total_features = array.shape[0]
            array = (array[:total_features] - scaler.data_min_[:total_features]) / (scaler.data_max_[:total_features] - scaler.data_min_[:total_features])   
            array = array.reshape(-1, model_shape[0], model_shape[1])
            
            # Inference 
            start_inference = time.time()
            predictions = model.predict(array).flatten()
            predictions = predictions * (scaler.data_max_[total_features:] - scaler.data_min_[total_features:]) + scaler.data_min_[total_features:]
            predictions = np.round(predictions).astype(int)
            print(predictions)
            predictions[predictions < 0] = 0
            elapsed_time = time.time() - start_inference
            elapsed_time_ms = math.ceil(elapsed_time * 1000)
            print(f"[Inference]: Predicted {inference_type} after {elapsed_time_ms} ms")

            
            
            remote_redis_client.set(f'gpu-data-{inference_type}', json.dumps(predictions.tolist()))
            gpu_sequence = int(remote_redis_client.get(f'gpu-sequence-{inference_type}') or 0) + 1
            remote_redis_client.set(f'gpu-sequence-{inference_type}', gpu_sequence)
            
            current_sequence_number = sequence



drql_actual_inference_thread = threading.Thread(target=inference, kwargs={'inference_type': 'actual', 'model': model})
drql_actual_inference_thread.start()



# drql_limit_inference_thread.join()
drql_actual_inference_thread.join()