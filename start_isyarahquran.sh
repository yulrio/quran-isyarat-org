#!/bin/bash
sleep 10

# Log waktu eksekusi
echo "Script executed at $(date)" >> /root/start_script.log

# Pindah ke direktori /home/flask-dataset
if cd /home/flask-dataset; then
    echo "Changed directory to /home/flask-dataset" >> /root/start_script.log
else
    echo "Failed to change directory to /home/flask-dataset" >> /root/start_script.log
    exit 1
fi

# Aktivasi virtual environment
if source venv/bin/activate; then
    echo "Virtual environment activated" >> /root/start_script.log
else
    echo "Failed to activate virtual environment" >> /root/start_script.log
    exit 1
fi

# Jalankan aplikasi Flask menggunakan Gunicorn
if gunicorn --bind 0.0.0.0:5000 main:app --daemon --limit-request-line 0; then
    echo "Gunicorn started successfully at $(date)" >> /root/start_script.log
else
    echo "Failed to start Gunicorn" >> /root/start_script.log
    exit 1
fi
