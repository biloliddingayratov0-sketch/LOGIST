FROM python:3.12-slim
WORKDIR /app/backend
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core
COPY backend .
RUN useradd --system app
USER app
CMD ["sh", "-c", "python manage.py migrate --noinput && daphne --proxy-headers -b 0.0.0.0 -p 8000 config.asgi:application"]
