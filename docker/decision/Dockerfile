FROM python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir paho-mqtt==2.1.0
COPY host /app/host
ENV PYTHONPATH=/app
CMD ["python", "-m", "host.decision_service"]
