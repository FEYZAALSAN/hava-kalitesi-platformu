# Temel imaj olarak Python Alpine kullanıyoruz (küçük boyutlu)
FROM python:3.10-alpine

# Gerekli sistem araçlarını yükleme (healthcheck ve hata ayıklama için)
RUN apk add --no-cache curl netcat-openbsd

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