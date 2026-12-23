FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends curl iproute2 iptables stress-ng && \
    curl -fsSLo /usr/local/bin/kubectl "https://dl.k8s.io/release/v1.31.4/bin/linux/amd64/kubectl" && \
    chmod +x /usr/local/bin/kubectl && rm -rf /var/lib/apt/lists/*
COPY chaos_platform/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY chaos_platform ./chaos_platform
ENV PYTHONPATH=/app
EXPOSE 8080
CMD ["uvicorn", "chaos_platform.api:app", "--host", "0.0.0.0", "--port", "8080"]
