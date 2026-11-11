import requests

url = "https://api.github.com/users/HPeng-111"

try:
    r = requests.get(url,timeout=10)
    if r.status_code != 200:
        print("没拿到数据，状态码是：",r.status_code)
    else:
        date = r.json()
        print(date["login"],"有",date["followers"],"个粉丝",date["public_repos"],"个仓库")
except Exception as e:
    print("请求出错:",e)