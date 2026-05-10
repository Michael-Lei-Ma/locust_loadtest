# -*- coding: utf-8 -*-
import random
import uuid
import os

# 获取当前文件名 不含扩展名
current_file_name = os.path.splitext(os.path.basename(__file__))[0]
# 读取 token 池
with open(f"payloads/{current_file_name}_token.txt", "r", encoding="utf-8") as f:
    TOKEN_POOL = [i.strip() for i in f.readlines() if i.strip()]


def build_request():
    """
    每次请求前动态生成：
    1、token
    2、headers
    3、json body
    """

    token = random.choice(TOKEN_POOL)


    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    return {
        "headers": headers,
    }