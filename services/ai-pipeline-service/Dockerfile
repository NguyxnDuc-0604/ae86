FROM python:3.11-slim-bookworm

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

# Cài đặt ffmpeg cho xử lý audio
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg curl ca-certificates unixodbc \
    && curl -fsSL https://packages.microsoft.com/config/debian/12/packages-microsoft-prod.deb -o /tmp/microsoft.deb \
    && dpkg -i /tmp/microsoft.deb \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y --no-install-recommends msodbcsql18 \
    && rm /tmp/microsoft.deb \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /app/output
EXPOSE 8000
CMD ["sh", "-c", "python setup_sqlserver.py --seed && exec python -m uvicorn main_fastapi:app --host 0.0.0.0 --port 8000"]
