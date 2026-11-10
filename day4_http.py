import requests

r = requests.get("https://api.github.com/users/this-user-does-not-exist-xyz123",timeout=10)
date = r.json()
print("状态码：",r.status_code)
print(r.text[:300])
print(date["login"],"有",date["followers"],"个粉丝",date["public_repos"],"个仓库")
print(type(date))