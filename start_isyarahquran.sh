#!/bin/bash

echo "Script executed at $(date)" >> /root/start_script.log

# Pindah ke direktori /home/flask-dataset
cd /home/flask-dataset || { echo "Failed to change directory to /home/flask-dataset" >> /root/start_script.log; exit 1; }

# Aktivasi virtual environment
source venv/bin/activate || { echo "Failed to activate virtual environment" >> /root/start_script.log; exit 1; }

# Jalankan aplikasi Flask menggunakan Gunicorn
gunicorn --bind 0.0.0.0:5000 main:app --daemon --limit-request-line 0 || { echo "Failed to start Gunicorn" >> /root/start_script.log; exit 1; }

echo "Gunicorn started successfully at $(date)" >> /root/start_script.log
