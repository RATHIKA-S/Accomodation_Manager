FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt "psycopg[binary]>=3.2,<3.4"
COPY --chown=10001:10001 . .
USER 10001
EXPOSE 8740
CMD ["sh","-c","python manage.py migrate && python manage.py seed && exec python server.py"]
