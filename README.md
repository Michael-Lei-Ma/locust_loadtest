# Locust API Stress Project

## What it supports

- Fixed GET/POST requests by CLI
- Dynamic GET/POST requests by Python request builder
- Real-time request logs to local JSONL files
- Real-time metrics logs
- Ramp load shape: 500 -> 1000 -> ... -> 5000
- Steady load shape: fixed user count for a duration
- Distributed mode: master + workers
- HTML report and CSV statistics from Locust
- Optional chart generation from CSV

## Install

```bash
pip install -r requirements.txt
```

## Single-machine run

```bash
locust -f locustfile.py --host http://127.0.0.1:8000 --headless --html reports/report.html --csv reports/stats
```

## Ramp example

```bash
locust -f locustfile.py ^
  --host http://172.17.139.128:8808 ^
  --headless ^
  --endpoint /v1/chat-messages ^
  --method POST ^
  --payload-module payloads.dify_payload ^
  --scenario ramp  ^
  --start-users 50 ^
  --step-users 10 ^
  --step-interval 5 ^
  --max-users 100 ^
  --duration 30s ^
```

## Steady example

```bash
locust -f locustfile.py ^
  --host http://172.17.139.128:8808 ^
  --headless ^
  --endpoint /v1/chat-messages ^
  --method POST ^
  --payload-module payloads.dify_payload ^
  --scenario steady ^
  --steady-users 100 ^
  --duration 30s 
```

## Dynamic request mode

```bash
locust -f locustfile.py ^
  --host http://172.17.139.128:8808 ^
  --headless ^
  --endpoint /v1/chat-messages ^
  --method POST ^
  --endpoint /api/v1/order/create ^
  --payload-module payloads ^
  --payload-fn build_request ^
  --scenario ramp ^
  --duration 10m ^
  --html reports/report.html ^
  --csv reports/stats
```

## Distributed mode

Master:
```bash
locust -f locustfile.py --master --host http://10.255.101.162:11024 --headless --html reports/report.html --csv reports/stats
```

Worker:
```bash
locust -f locustfile.py --worker --master-host <master-ip> --master-port 5557
```

## Notes

- Locust uses cooperative concurrency and custom load shapes for user ramping.
- For higher throughput, `FastHttpUser` is used instead of `HttpUser`.
- HTML report already includes charts; CSV can be turned into extra PNG charts with `analyze_csv.py`.
