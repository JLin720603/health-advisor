FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY corpus/ ./corpus/
COPY src/ ./src/
COPY generate_corpus.py .

EXPOSE 8765

CMD ["uvicorn", "src.app:app", "--host", "0.0.0.0", "--port", "8765"]
