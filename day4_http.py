"""D4 · 2026-11-10 建，11-11 修（真实用户名 + 状态码 + 超时）· 调 GitHub 公开接口，拿真实数据
运行：python day4_http.py

说明：本机若开着 GitHub 加速工具（Watt Toolkit / Steam++），它会用自签证书
      接管 api.github.com。所以这里显式指定 ca_bundle.pem —— 里面是正常根证书
      + 加速工具的根证书，两种情况下都能验证通过。
"""
import os

import requests

BASE = os.path.dirname(os.path.abspath(__file__))
CA = os.path.join(BASE, "ca_bundle.pem")

url = "https://api.github.com/users/HPeng-111"

try:
    r = requests.get(url, timeout=10, verify=CA)
    if r.status_code != 200:
        print("没拿到数据，状态码是：", r.status_code)
    else:
        data = r.json()
        print(data["login"], "有", data["followers"], "个粉丝", data["public_repos"], "个仓库")
except Exception as e:
    print("请求出错:", e)
