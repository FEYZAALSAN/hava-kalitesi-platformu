# Temel imaj olarak Python Alpine kullanıyoruz
FROM python:3.10-alpine

# PostgreSQL (psycopg2) için gerekli sistem kütüphanelerini yükleme
RUN apk add --no-cache gcc musl-dev postgresql-dev curl netcat-openbsd

# Çalışma dizinini ayarlama
WORKDIR /app

# Gerekli bağımlılıkları kopyalama
COPY requirements.txt .

# Bağımlılıkları yükleme
RUN pip install --no-cache-dir -r requirements.txt

# Uygulama kodunu kopyalama
COPY . .

# FastAPI uygulamasını Uvicorn ile çalıştırma
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]