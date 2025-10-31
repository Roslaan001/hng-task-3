#!/usr/bin/env python3
import os
import re
import time
import json
import requests
from collections import deque

# Configuration
SLACK_WEBHOOK = os.getenv('SLACK_WEBHOOK_URL', '')
ERROR_THRESHOLD = float(os.getenv('ERROR_RATE_THRESHOLD', '2'))
WINDOW_SIZE = int(os.getenv('WINDOW_SIZE', '200'))
COOLDOWN = int(os.getenv('ALERT_COOLDOWN_SEC', '300'))

# State
last_pool = None
request_window = deque(maxlen=WINDOW_SIZE)
last_failover_alert = 0
last_error_alert = 0

def send_alert(message):
    print(f"ALERT: {message}")
    if SLACK_WEBHOOK:
        try:
            payload = {
                "text": "🚨 Blue/Green Deployment Alert",
                "attachments": [{
                    "color": "danger",
                    "fields": [{"title": "Alert", "value": message}]
                }]
            }
            requests.post(SLACK_WEBHOOK, json=payload, timeout=5)
        except:
            pass

def parse_log(line):
    match = re.search(r'pool="([^"]*)".*upstream_status="([^"]*)"', line)
    if not match:
        return None
    
    pool, upstream_status = match.groups()
    status_match = re.search(r'" (\d{3}) ', line)
    status = int(status_match.group(1)) if status_match else 0
    
    return {'pool': pool, 'status': status}

def check_failover(pool):
    global last_pool, last_failover_alert
    if last_pool and last_pool != pool:
        now = time.time()
        if now - last_failover_alert > COOLDOWN:
            send_alert(f"Failover Detected: {last_pool} → {pool}")
            last_failover_alert = now
    last_pool = pool

def check_error_rate():
    global last_error_alert
    if len(request_window) < 50:
        return
    
    errors = sum(1 for r in request_window if r['status'] >= 500)
    rate = (errors / len(request_window)) * 100
    
    if rate > ERROR_THRESHOLD:
        now = time.time()
        if now - last_error_alert > COOLDOWN:
            send_alert(f"High Error Rate: {rate:.1f}% (threshold: {ERROR_THRESHOLD}%)")
            last_error_alert = now

print("Starting log watcher")
log_file = '/shared/access.log'

while not os.path.exists(log_file):
    time.sleep(1)

with open(log_file, 'r') as f:
    f.seek(0, 2)
    while True:
        line = f.readline()
        if not line:
            time.sleep(0.1)
            continue
        
        parsed = parse_log(line)
        if parsed:
            request_window.append(parsed)
            if parsed['pool']:
                check_failover(parsed['pool'])
            check_error_rate()
