import requests
import json
import time
import random
import sys
import argparse
import os # YENI EKLENDI: Ortam değişkenlerini okumak için
from datetime import datetime

# --- Sabitler ve Argüman Ayarları ---

# API URL'sini ortam değişkeninden al. Docker'da bu, ingestion_service:8000 olacak.
API_URL = os.getenv("API_URL", "http://localhost:8000/api/v1/data/ingest")

def parse_args():
    """Komut satırı argümanlarını ayrıştırır."""
    parser = argparse.ArgumentParser(description="Hava kalitesi verisi otomatik test scripti.")
    # Argümanlar, Docker Compose'dan komut satırı olarak gelecektir.
    parser.add_argument('--duration', type=int, default=30, help='Scriptin çalışma süresi (saniye). Varsayılan: 30')
    parser.add_argument('--rate', type=int, default=10, help='Saniyede atılacak istek sayısı (RPS). Varsayılan: 10')
    parser.add_argument('--anomaly-chance', type=int, default=30, help='Anomali oluşturma olasılığı (yüzde). Varsayılan: 30')
    return parser.parse_args()

def generate_random_data(anomaly_chance):
    """
    Rastgele hava kalitesi verisi ve anomali senaryoları üretir.
    """
    # Rastgele konum (Float olarak oluşturulur, Python ile güvenilirdir)
    latitude = round(random.uniform(37.0, 38.5), 5)
    longitude = round(random.uniform(26.0, 28.5), 5)

    # Rastgele temel kirlilik değerleri
    pm25_base = round(random.uniform(10.0, 30.0), 2)
    pm10_base = round(random.uniform(25.0, 50.0), 2)
    
    # Anomali kontrolü
    if random.randint(1, 100) <= anomaly_chance:
        # ANOMALİ SENARYOSU
        pm25 = round(pm25_base * random.uniform(3, 5) + 50, 2)
        pm10 = round(pm25 * 1.5, 2)
        status = "ANOMALY"
    else:
        # NORMAL SENARYO
        pm25 = pm25_base
        pm10 = pm10_base
        status = "NORMAL"

    # Diğer parametreler
    no2 = round(random.uniform(0.010, 0.050), 3)
    so2 = round(random.uniform(0.003, 0.013), 3)
    o3 = round(random.uniform(0.040, 0.090), 3)

    data = {
        "latitude": latitude,
        "longitude": longitude,
        "pm25": pm25,
        "pm10": pm10,
        "no2": no2,
        "so2": so2,
        "o3": o3
    }
    return data, status

def run_test(duration, rate, anomaly_chance):
    """Ana test döngüsünü çalıştırır."""
    
    start_time = time.time()
    end_time = start_time + duration
    requests_per_second = rate
    
    # Saniyede 10 istek için 0.1 saniye bekleme
    sleep_time = 1.0 / requests_per_second 
    
    request_count = 0
    success_count = 0
    
    print("--- Otomatik Test Başlatılıyor (Python Container) ---")
    print(f"API Bağlantısı: {API_URL}")
    print(f"Süre: {duration} sn | İstek Hızı: {rate} istek/sn | Anomali Olasılığı: {anomaly_chance}%")
    
    session = requests.Session()
    
    while time.time() < end_time:
        
        data, status = generate_random_data(anomaly_chance)
        
        try:
            # API'ye POST isteği gönderme (Güvenilir Python JSON)
            response = session.post(API_URL, json=data, timeout=5)
            
            if response.status_code == 200:
                success_count += 1
                print(f"{datetime.now().strftime('%H:%M:%S')} | [SUCCESS] | {status:8} | PM2.5: {data['pm25']:5} | Konum: {data['latitude']:.3f}, {data['longitude']:.3f}")
            else:
                # API 422 (Doğrulama hatası) dönerse, logla
                error_detail = response.json().get('detail', 'Bilinmeyen Hata') if response.content else 'Boş Yanıt'
                print(f"{datetime.now().strftime('%H:%M:%S')} | [HATA] HTTP: {response.status_code} | Detay: {error_detail}")
        
        except requests.exceptions.RequestException as e:
            # Bağlantı zaman aşımı gibi kritik hatalar
            print(f"{datetime.now().strftime('%H:%M:%S')} | [KRİTİK HATA] Bağlantı kurulamadı: {e}")

        request_count += 1
        time.sleep(sleep_time)

    print("--- Otomatik Test Tamamlandı ---")
    print(f"Toplam İstek: {request_count} | Başarılı İstek: {success_count}")

if __name__ == "__main__":
    args = parse_args()
    run_test(args.duration, args.rate, args.anomaly_chance)