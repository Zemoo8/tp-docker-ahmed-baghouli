FROM python:3.12-slim
WORKDIR /app
ENV APP_VERSION=2.0
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Nouvelle ligne : crée le dossier où le compteur sera écrit
RUN mkdir -p /data
EXPOSE 5000
CMD ["python", "app.py"]
