#!/bin/bash

# API'nin URL'si
API_URL="http://localhost:8000/api/v1/data/ingest"

# Gönderilecek örnek Hava Kalitesi Verisi (Sadece API modelinin beklediği alanlar)
JSON_DATA='{
    "latitude": 38.419,
    "longitude": 27.128,
    "pm25": 12.5,
    "pm10": 24.8,
    "o3": 0.051,
    "no2": 0.032,
    "so2": 0.005
}'

echo "Gönderilen Veri: $JSON_DATA"

# curl komutu ile API'ye POST isteği gönderme
# -X POST: HTTP metodunu belirler
# -H 'Content-Type: application/json': Gönderilen verinin JSON olduğunu belirtir
# -d "$JSON_DATA": Gönderilecek veriyi içerir
# -s: Sessiz mod (ilerleme çubuğunu gizler)
# -w "\nHTTP Durumu: %{http_code}\n": HTTP durum kodunu çıktı olarak gösterir

RESPONSE=$(curl -X POST \
  -H "Content-Type: application/json" \
  -d "$JSON_DATA" \
  -s \
  -w "\nHTTP Durumu: %{http_code}\n" \
  "$API_URL")

echo "API Yanıtı:"
echo "$RESPONSE"