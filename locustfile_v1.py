# -*- coding: utf-8 -*-
# locustfile.py
# -*- coding: utf-8 -*-

import os
import json
from locust import HttpUser, task, between, events
from locust.exception import RescheduleTask
from locust.shape import LoadTestShape


class ApiUser(HttpUser):
    # 用户思考时间：1~3 秒
    # wait_time = between(0.1, 0.3)

    # 这里换成你的目标地址；也可以在命令行里用 --host 覆盖
    host = os.getenv("TARGET_HOST", "http://10.255.101.162:11024")


    def _headers(self):
        return {
            "Authorization": f"Bearer bf1ff3338ff74477a81f3c5713b1132d"
        }

    @task
    def query_user_info(self):
        with self.client.get(
            "/support/message/getUnreadCount",
            headers=self._headers(),
            name="GET getUnreadCount",
            catch_response=True,
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"unexpected status: {response.status_code}")


class SpikeShape(LoadTestShape):
    """
    可选：阶梯/突刺曲线。
    约定：
    0-60s:   100 users, spawn 20/s
    60-120s: 500 users, spawn 100/s
    120-180s:1000 users, spawn 200/s
    180s 后结束
    """
    stages = [
        {"duration": 60, "users": 100, "spawn_rate": 20},
        {"duration": 120, "users": 500, "spawn_rate": 100},
        {"duration": 180, "users": 1000, "spawn_rate": 200},
    ]

    def tick(self):
        run_time = self.get_run_time()

        for stage in self.stages:
            if run_time < stage["duration"]:
                return (stage["users"], stage["spawn_rate"])

        return None