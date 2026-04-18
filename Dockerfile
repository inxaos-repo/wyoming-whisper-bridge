FROM python:3.12-slim

LABEL org.opencontainers.image.source="https://github.com/inxaos-repo/wyoming-whisper-bridge"
LABEL org.opencontainers.image.description="Wyoming protocol bridge for faster-whisper STT"
LABEL org.opencontainers.image.licenses="MIT"

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY server.py .

ENTRYPOINT ["python", "server.py"]
CMD ["--whisper-url", "http://localhost:8030", "--uri", "tcp://0.0.0.0:10300"]

EXPOSE 10300
