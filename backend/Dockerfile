FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt \
    && useradd -m blog

COPY app.py /app/app.py
COPY test_app.py /app/test_app.py
COPY templates/ /app/templates/
COPY static/ /app/static/

USER blog

EXPOSE 5000

CMD ["gunicorn","--bind","0.0.0.0:5000","--workers","1","--threads","4","--access-logfile","-","app:app"]
