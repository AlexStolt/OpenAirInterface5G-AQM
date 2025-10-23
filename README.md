# AQM in Dissagregated 5G and Beyond Cellular Networks

If you use this code or find it helpful in your research, please cite our work as follows:

```
@INPROCEEDINGS{10449568,
  author={Stoltidis, Alexandros and Choumas, Kostas and Korakis, Thanasis},
  booktitle={2024 19th Wireless On-Demand Network Systems and Services Conference (WONS)}, 
  title={Active Queue Management in Disaggregated 5G and Beyond Cellular Networks Using Machine Learning}, 
  year={2024},
  pages={113-120},
  doi={10.23919/WONS60642.2024.10449568}
}

@article{STOLTIDIS2025108108,
title = {Active queue management in 5G and beyond cellular networks using Machine Learning},
journal = {Computer Communications},
volume = {236},
pages = {108108},
year = {2025},
issn = {0140-3664},
doi = {https://doi.org/10.1016/j.comcom.2025.108108},
url = {https://www.sciencedirect.com/science/article/pii/S0140366425000659},
author = {Alexandros Stoltidis and Kostas Choumas and Thanasis Korakis},
}

```

## Installation

This section describes how to build and set up the core components for our paper, including the CN, Near-RT RIC, OAI5G, OAI5G-DRQL, and the UE.
Each component can be built individually using the provided ```build.sh``` script.

### Initial Build

This step covers the initial setup and full build of all main components, including the Core Network, Near-RT RIC, OAI5G, OAI5G-DRQL, and UE. 
Each target installs its dependencies and prepares the environment for deployment.

#### Pull the CN Images
To pull the container images required for the CN:

```./build.sh cn```

#### Build the Near-RT RIC

To perform the initial installation and build Near-RT RIC (FlexRIC) along with all dependencies, firstly install Swig following this [tutorial](https://github.com/AlexStolt/OpenAirInterface5G-AQM/tree/main/flexric) and then run:

```./build.sh ric```

#### Build OAI5G-DRQL and the UE

To perform the initial installation and build OAI5G-DRQL along with all dependencies, run:

```./build.sh drql-d```

### Subsequent Builds

After completing the initial setup, you can perform subsequent builds to update or rebuild individual components without reinstalling their dependencies.

#### Build OAI5G-DRQL

Once the dependencies are set up, you can rebuild or update OAI5G-DRQL alone using:

```./build.sh drql```

## Deployment

Follow the steps below to deploy the CN, the CU/DU and the UE.

### Deploy the CN 
Run the following command to deploy the CN:

```./deploy.sh cn```

### Deploy the CU and the DU

To deploy the CU, run:

```./deploy.sh cu-drql-ric```

Then, to deploy the DU, run:

```./deploy.sh du-drql-ric```

### Deploy the UE

Finally, connect the UE device with:

```./deploy.sh ue```


## Running DRQL

First, run the baseline (original) version of DRLQ with no latency between the CU and DU to measure its performance under ideal conditions.
Execute the following command for the UE:

```./client.sh no-delay```

and then the following command for the CN:

```./server.sh```

This setup will initiate a ping from the UE to the CN and establish a downlink from the CN to the UE, causing bufferbloat to occur on the downlink path.

### Collecting Data for AI/ML Training

Before starting data collection, edit the ```delay.sh``` script to ensure the following latency settings are correctly configured:
1. Zero latency between the CU and DU
2. Zero latency between the Near-RT RIC and the CU
3. Bidirectional latency between the Near-RT RIC and the DU

These settings ensure that the dataset accurately reflects the target training conditions for AI/ML model development.

### Running the Near-RT RIC and Collecting Training Data

Once the latency settings have been configured in ```delay.sh```, follow these steps to run the Near-RT RIC and collect data for training:

1. Start the Near-RT RIC: ```./deploy.sh ric```
2. Simulate the configured latency and mobility conditions: ```./client.sh delay``` and ```./server.sh```
3. Collect performance measurements for DRLQ training: ```./deploy.sh drql-train```

These steps will deploy the Near-RT RIC, apply the specified latency between network components, and gather measurements across the protocol stack to generate datasets for AI/ML model training.

> To verify that the latency configuration is correct, run the following command to measure latency between the Near-RT RIC and the DU:

> ```./deploy.sh ric-delay-du```

> Then, run this command to measure latency between the Near-RT RIC and the CU:

> ```./deploy.sh ric-delay-cu```


### Training the Model

The model training process consists of **three main stages**, data preparation, preprocessing, and model training, followed by an optional fine-tuning step.

1. Create and improve the alignment of the dataset: ```python3 ML/create_network_wide_dataset.py <...>```
> This script processes the raw data, aligns it in time, cleans it, computes the per-millisecond metrics, fills missing values, and outputs a single dataset suitable for AI/ML.

2. Preprocess the created dataset: ```python3 ML/preprocess.py.py <...>```
> This script transforms the dataset into a supervised learning format by slicing it into sliding windows of past data and pairing each window with future RLC measurements that the model is trained to predict.

3. Training: ```python3 ML/hypertuner.py.py <...>```

> This script trains an LSTM using Keras Tuner.

3. Fine-Tunng (Optional): ```python3 ML/train.py.py <...>```
> This reuses the previously saved model architecture and weights and retrains it on new or extended datasets.

### Inference

Ensure that CN, CU, DU, and UE components are deployed alongside the Near-RT RIC.
Run the AI/ML model for inference (on a machine with Nvidia GPU):

```python3 ML/inference.py <...>```

> **Note**: Make sure the Redis service is running and verify the IP address that ```ML/inference.py``` connects to.

Run the xAPP:

```./deploy.sh drql```

> **Note 1**: Confirm that the xApp is configured with the correct Redis IP address.

Execute UE mobility along with latency measurements between the CU and DU:

```./deploy.sh client.sh delay``` and ```./server.sh```


## Additional Information

This implentation was based on

1. OpenAirInterface5G Commit: 9b640292179b441186ae66c4e3d54faba6f618e7
2. FlexRIC Commit: 29af8408afad3da36824bd7912562202023ae924

At the time of writing, the deployment was fully functional.
Before reporting any issues, please ensure that you can successfully deploy the original repositories and perform basic end-to-end connectivity tests (e.g., ping) to confirm your setup is working correctly.


