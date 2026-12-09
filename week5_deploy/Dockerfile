FROM python:3.11-slim

WORKDIR /app

# 先装依赖，利用 Docker 层缓存：requirements.txt 没变就不重装
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 再拷代码（代码改动不会导致重装依赖）
COPY . .

# HF Spaces 要求应用监听 7860 端口
EXPOSE 7860

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860"]
