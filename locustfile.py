# -*- coding: utf-8 -*-
import json
import time
import logging
import traceback
import importlib
from datetime import datetime
from pathlib import Path

import gevent
from gevent.lock import Semaphore

from locust import FastHttpUser, task, events
from locust.shape import LoadTestShape


# ==========================================
# 报告目录
# ==========================================
RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S")
REPORT_DIR = Path("reports") / RUN_ID
REPORT_DIR.mkdir(parents=True, exist_ok=True)

LOG_FILE = REPORT_DIR / f"api_response_{RUN_ID}.log"

# ==========================================
# 日志
# ==========================================
logger = logging.getLogger(str(LOG_FILE))
logger.setLevel(logging.INFO)
logger.propagate = False  # 避免重复输出到 root logger

file_handler = None


def init_file_logger():
    global file_handler
    if file_handler is not None:
        return

    file_handler = logging.FileHandler(str(LOG_FILE), encoding="utf-8", mode="a")
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s"
    ))
    logger.addHandler(file_handler)




# ==========================================
# 全局统计
# ==========================================
TOTAL = 0
SUCCESS = 0
FAIL = 0
TEST_START_TS = None
STAT_LOCK = Semaphore()
SUMMARY_GREENLET = None


# ==========================================
# 自定义参数
# ==========================================
@events.init_command_line_parser.add_listener
def _(parser):
    parser.add_argument("--endpoint", type=str, required=True, help="接口路径，例如 /v1/chat-messages")
    parser.add_argument("--method", type=str, default="POST", help="GET / POST / PUT / DELETE ...")
    parser.add_argument("--payload-module", type=str, help="请求体模块，例如 payloads.dify_payload")
    parser.add_argument("--scenario", type=str, default="ramp", help="ramp / steady")
    parser.add_argument("--duration", type=str, default="10m", help="例如 30s / 10m / 1h")

    # ramp
    parser.add_argument("--start-users", type=int, default=500)
    parser.add_argument("--step-users", type=int, default=500)
    parser.add_argument("--step-interval", type=int, default=1)
    parser.add_argument("--max-users", type=int, default=5000)

    # steady
    parser.add_argument("--steady-users", type=int, default=1000)


# ==========================================
# 初始化：自动指定 html/csv 输出到 reports/<RUN_ID>/
# ==========================================
@events.init.add_listener
def on_init(environment, **kwargs):
    options = environment.parsed_options

    # 如果命令行没有显式传 --html / --csv，就自动补上
    if not getattr(options, "html", None):
        options.html = str(REPORT_DIR / "report.html")

    if not getattr(options, "csv", None):
        options.csv = str(REPORT_DIR / "stats")
    init_file_logger()
    logger.info("==========================================")
    logger.info("RUN_ID      : %s", RUN_ID)
    logger.info("REPORT_DIR  : %s", REPORT_DIR)
    logger.info("HTML        : %s", options.html)
    logger.info("CSV PREFIX  : %s", options.csv)
    logger.info("LOG_FILE    : %s", LOG_FILE)
    logger.info("==========================================")


# ==========================================
# 时间解析
# ==========================================
def parse_time(s: str) -> int:
    s = s.strip().lower()
    if s.endswith("m"):
        return int(s[:-1]) * 60
    if s.endswith("h"):
        return int(s[:-1]) * 3600
    if s.endswith("s"):
        return int(s[:-1])
    return int(s)


# ==========================================
# 动态负载模型
# ==========================================
class StageShape(LoadTestShape):
    def tick(self):
        options = self.runner.environment.parsed_options
        run_time = self.get_run_time()
        duration_seconds = parse_time(options.duration)

        if run_time > duration_seconds:
            return None

        if options.scenario == "steady":
            return (options.steady_users, options.steady_users)

        # ramp
        current_users = options.start_users + (
            int(run_time / options.step_interval) * options.step_users
        )
        current_users = min(current_users, options.max_users)

        return (current_users, options.step_users)


# ==========================================
# 实时统计
# ==========================================
def snapshot_metrics():
    with STAT_LOCK:
        total = TOTAL
        success = SUCCESS
        fail = FAIL
        start_ts = TEST_START_TS

    elapsed = max(time.time() - start_ts, 0.001) if start_ts else 0.001
    success_rate = round((success / total * 100), 2) if total else 0.0
    fail_rate = round((fail / total * 100), 2) if total else 0.0
    tps = round(total / elapsed, 2)

    return {
        "TOTAL": total,
        "SUCCESS": success,
        "FAIL": fail,
        "SUCCESS_RATE": success_rate,
        "FAIL_RATE": fail_rate,
        "TPS": tps,
        "ELAPSED": round(elapsed, 2),
    }


def periodic_summary():
    while True:
        gevent.sleep(5)
        m = snapshot_metrics()
        logger.info(json.dumps({"status": "SUMMARY", **m}, ensure_ascii=False))


@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    global TEST_START_TS, SUMMARY_GREENLET
    TEST_START_TS = time.time()

    if SUMMARY_GREENLET is None or SUMMARY_GREENLET.dead:
        SUMMARY_GREENLET = gevent.spawn(periodic_summary)

    logger.info("Test started, RUN_ID=%s", RUN_ID)


@events.quitting.add_listener
def on_quitting(environment, **kwargs):
    global SUMMARY_GREENLET, file_handler

    if SUMMARY_GREENLET is not None and not SUMMARY_GREENLET.dead:
        SUMMARY_GREENLET.kill()

    logger.info("Final summary: %s", json.dumps(snapshot_metrics(), ensure_ascii=False))

    if file_handler is not None:
        file_handler.flush()
        file_handler.close()
        logger.removeHandler(file_handler)
        file_handler = None

@events.request.add_listener
def request_handler(
    request_type,
    name,
    response_time,
    response_length,
    response,
    context,
    exception,
    **kwargs
):
    global TOTAL, SUCCESS, FAIL

    with STAT_LOCK:
        TOTAL += 1

        if exception:
            FAIL += 1
            logger.error(json.dumps({
                "status": "FAIL",
                "request_type": request_type,
                "name": name,
                "rt": response_time,
                "error": str(exception)
            }, ensure_ascii=False))
        else:
            SUCCESS += 1
            logger.info(json.dumps({
                "status": "SUCCESS",
                "request_type": request_type,
                "name": name,
                "rt": response_time,
                "response_size": response_length
            }, ensure_ascii=False))


# ==========================================
# 用户行为
# ==========================================
class ApiUser(FastHttpUser):
    network_timeout = 60.0
    connection_timeout = 60.0
    payload_builder = None

    def on_start(self):
        options = self.environment.parsed_options

        if options.payload_module:
            module = importlib.import_module(options.payload_module)

            if not hasattr(module, "build_request"):
                raise AttributeError(
                    f"{options.payload_module} must provide build_request()"
                )

            self.payload_builder = module.build_request

    @task
    def api_test(self):
        options = self.environment.parsed_options

        try:
            request_data = self.payload_builder() if self.payload_builder else {}

            # 兼容 payloads.dify_payload:
            # return {
            #   "headers": headers,
            #   "json": json_data
            # }
            headers = request_data.get("headers", {})
            params = request_data.get("params")
            json_data = request_data.get("json")
            data = request_data.get("data")
            files = request_data.get("files")
            timeout = request_data.get("timeout", 120)
            name = request_data.get("name")  # 可选：用于统计分组

            request_kwargs = {
                "headers": headers,
                "catch_response": True,
                "timeout": timeout,
            }

            if params is not None:
                request_kwargs["params"] = params
            if json_data is not None:
                request_kwargs["json"] = json_data
            if data is not None:
                request_kwargs["data"] = data
            if files is not None:
                request_kwargs["files"] = files
            if name is not None:
                request_kwargs["name"] = name

            with self.client.request(
                method=options.method,
                url=options.endpoint,
                **request_kwargs
            ) as response:
                if 200 <= response.status_code < 300:
                    response.success()
                else:
                    response.failure(f"HTTP {response.status_code}")

        except Exception:
            logger.error(traceback.format_exc())

