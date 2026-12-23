FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY catalogue.json regions.py server.py engine.py intelligence.py policy.py setup_models.py vision.py rules.json ./
COPY out ./out
CMD ["python","-m","uvicorn","server:app","--host","0.0.0.0","--port","8000"]
