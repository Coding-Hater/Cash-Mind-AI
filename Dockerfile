FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 CASHMIND_DB=/app/data/cashmind.sqlite3
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && useradd -u 10001 --create-home cashmind \
    && mkdir -p /app/data && chown cashmind:cashmind /app/data
COPY cashmind/ cashmind/
USER cashmind
EXPOSE 8000
HEALTHCHECK --interval=20s --timeout=5s --start-period=12s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health',timeout=3)"
CMD ["python", "-m", "uvicorn", "cashmind.api:app", "--host", "0.0.0.0", "--port", "8000"]
