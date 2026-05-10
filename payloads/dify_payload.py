# -*- coding: utf-8 -*-
import random
import uuid
import time

# 城市池
CITY_LIST = [
    "San Francisco",
    "New York",
    "Tokyo",
    "Paris",
    "Singapore",
    "Beijing"
]

# 问题池
QUERY_LIST = [
    "What are the specs of the iPhone 13 Pro Max?",
    "Tell me about Tesla Model Y",
    "What is Python asyncio?",
    "Explain Kubernetes ingress",
    "How does Redis cluster work?",
    "云南省丽江市天星村委会"
]

# 读取 token 池
with open("payloads/dify_payload_token.txt", "r", encoding="utf-8") as f:
    TOKEN_POOL = [i.strip() for i in f.readlines() if i.strip()]


def build_request():
    """
    每次请求前动态生成：
    1、token
    2、headers
    3、json body
    """

    token = random.choice(TOKEN_POOL)

    city = random.choice(CITY_LIST)

    query = random.choice(QUERY_LIST)

    user_id = str(uuid.uuid4())

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    json_data = {
        "inputs": {
            "city": city
        },
        "query": query,
        "response_mode": "blocking",
        "conversation_id": "",
        "user": user_id,
        "files": [
            {
                "type": "image",
                "transfer_method": "remote_url",
                "url": "https://cloud.dify.ai/logo/logo-site.png"
            }
        ]
    }

    return {
        "headers": headers,
        "json": json_data
    }