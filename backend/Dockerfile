FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
 && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# entrypoint.sh ni bajariladigan qilamiz
RUN chmod +x /app/entrypoint.sh

EXPOSE 8000

# CMD o'rniga ENTRYPOINT: DB kutish → alembic → seed → uvicorn
ENTRYPOINT ["/app/entrypoint.sh"]
