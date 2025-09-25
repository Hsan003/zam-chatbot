#!/bin/bash
# Install git
apt-get update && apt-get install -y git

sudo apt-get install -y libpython3.10 libpython3.10-stdlib

# Start your FastAPI app
python run.py
