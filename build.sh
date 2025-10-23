#!/bin/bash

DRQL=openairinterface5g-drql/cmake_targets/build_oai

if [ $1 = cn ]; then
  docker pull mysql:8.0
  docker pull oaisoftwarealliance/oai-amf:v2.0.0
  docker pull oaisoftwarealliance/oai-smf:v2.0.0
  docker pull oaisoftwarealliance/oai-upf:v2.0.0
  docker pull oaisoftwarealliance/trf-gen-cn5g:focal

elif [ $1 = ric ]; then
  sudo rm flexric/build -rf
  cd flexric && mkdir build && cd build && cmake .. && make -j8 
  sudo make install
  cd ../../

# Install with dependencies (initial installation)
elif [ $1 = drql-d ]; then
  sudo $DRQL -c -C -I -w SIMU --gNB --nrUE --build-e2 --build-lib telnetsrv

# Install without dependencies (after the initial installation)
elif [ $1 = drql ]; then
  sudo $DRQL --gNB --build-e2

fi