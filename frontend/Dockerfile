# Geliştirme ortamı için Node.js kullanıyoruz
FROM node:20-alpine

# Konteyner içinde çalışma dizinini ayarla
WORKDIR /app

# Paket dosyalarını kopyala
COPY package*.json ./

# Bağımlılıkları yükle
RUN npm install

# Proje dosyalarını kopyala
COPY . .

# Vite'ın varsayılan portu 5173'ü aç
EXPOSE 5173

# Frontend geliştirme sunucusunu başlat (host 0.0.0.0 ile dışarıya aç)
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]