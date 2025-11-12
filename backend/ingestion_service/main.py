from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from kafka import KafkaProducer
import os
import json
import logging
from datetime import datetime
import psycopg2
from psycopg2 import extras
import time # DB bağlantısı için eklendi

# Logging ayarları
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- DB BAĞLANTI BİLGİLERİ ---
POSTGRES_USER = os.getenv('POSTGRES_USER', 'user')
POSTGRES_PASSWORD = os.getenv('POSTGRES_PASSWORD', 'password')
POSTGRES_HOST = os.getenv('POSTGRES_HOST', 'postgres_db')
POSTGRES_DB = os.getenv('POSTGRES_DB', 'air_quality_db')
POSTGRES_PORT = os.getenv('POSTGRES_PORT', '5432')

# --- FastAPI Uygulamasını Oluşturma ---
app = FastAPI(
    title="Air Quality Ingestion & Query Service (Microservice 1 & Query)",
    description="Hava kalitesi verilerini alır ve sorgular."
)

# --- Veri Modeli (Schema) ---
class AirQualityData(BaseModel):
    latitude: float
    longitude: float
    pm25: float = None
    pm10: float = None
    no2: float = None
    so2: float = None
    o3: float = None
    def model_post_init(self, __context):
        if not any([self.pm25, self.pm10, self.no2, self.so2, self.o3]):
            raise ValueError("En az bir kirlilik parametresi girilmelidir.")

# --- Kafka Üreticisi Ayarları (Veri Gönderimi) ---
KAFKA_BROKER = os.getenv('KAFKA_BROKER', 'kafka:29092')
KAFKA_TOPIC_RAW = "raw_air_data"
try:
    producer = KafkaProducer(
        bootstrap_servers=[KAFKA_BROKER],
        value_serializer=lambda v: json.dumps(v).encode('utf-8'),
        api_version=(0, 10, 1)
    )
except Exception as e:
    logger.error(f"Kafka bağlantı hatası: {e}")

# --- DB Bağlantı Fonksiyonu (Query Endpoint için) ---
def get_db_conn(max_retries=5):
    retries = 0
    while retries < max_retries:
        try:
            conn = psycopg2.connect(
                host=POSTGRES_HOST,
                database=POSTGRES_DB,
                user=POSTGRES_USER,
                password=POSTGRES_PASSWORD,
                port=POSTGRES_PORT
            )
            return conn
        except Exception as e:
            retries += 1
            time.sleep(1)
    raise HTTPException(status_code=503, detail="Veritabanı bağlantısı kurulamadı.")


# --- API ENDPOINTS ---

@app.get("/")
def read_root():
    return {"status": "ok", "service": "Ingestion & Query Service", "kafka_broker": KAFKA_BROKER}

@app.post("/api/v1/data/ingest")
async def ingest_air_data(data: AirQualityData):
    """Hava kalitesi verilerini alır ve Kafka kuyruğuna gönderir."""
    if 'producer' not in globals():
         raise HTTPException(status_code=500, detail="Kafka Producer başlatılamadı.")

    timestamp = datetime.utcnow().isoformat()
    message_data = data.model_dump()
    message_data["timestamp"] = timestamp
    
    try:
        producer.send(KAFKA_TOPIC_RAW, value=message_data)
        producer.flush() 
        return {"status": "success", "message": "Veri başarıyla kuyruğa alındı.", "data": message_data}
    except Exception as e:
        raise HTTPException(status_code=500, detail="Veri kuyruğa gönderilemedi. Sunucu hatası.")

@app.get("/api/v1/data/query")
async def query_air_data(
    latitude: float = Query(..., description="Sorgulanacak konumun enlemi"),
    longitude: float = Query(..., description="Sorgulanacak konumun boylamı"),
    radius_km: int = Query(25, description="Coğrafi yarıçap (km)"),
    start_time: str = Query("2025-01-01T00:00:00Z", description="Başlangıç zamanı (ISO formatı)"),
    end_time: str = Query(None, description="Bitiş zamanı (ISO formatı)")
):
    """Belirli bir konum ve zaman aralığı için en son hava kalitesi verilerini getirir."""
    conn = get_db_conn()
    
    # NOT: TimescaleDB coğrafi fonksiyonları (ST_DWithin) kullanılmıyor. Basit Yarıçap (bbox) kullanacağız.
    # Gerçek projede PostGIS entegrasyonu gerekir.
    
    # Basitleştirilmiş sorgu: Sadece son 50 kaydı getir (görselleştirme için)
    query = """
        SELECT time, latitude, longitude, pm25, pm10, is_anomaly, anomaly_type 
        FROM air_quality_data
        ORDER BY time DESC
        LIMIT 50;
    """
    
    try:
        cursor = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
        cursor.execute(query)
        records = cursor.fetchall()
        
        # Sonuçları JSON formatına çevirme
        results = [{k: v for k, v in record.items()} for record in records]

        return results
    except Exception as e:
        logger.error(f"Veritabanı sorgulama hatası: {e}")
        raise HTTPException(status_code=500, detail="Veri sorgulanırken sunucu hatası oluştu.")
    finally:
        conn.close()

@app.get("/api/v1/anomalies/list")
async def list_anomalies(
    start_time: str = Query("2025-01-01T00:00:00Z", description="Başlangıç zamanı"),
    status: str = Query("ACTIVE", description="Uyarı durumu (ACTIVE/RESOLVED)")
):
    """Belirli bir zaman aralığında tespit edilen anomalileri listeler."""
    conn = get_db_conn()
    
    query = """
        SELECT time, latitude, longitude, pollutant, value, reason 
        FROM alerts
        WHERE status = %s AND time >= %s
        ORDER BY time DESC;
    """
    
    try:
        cursor = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
        cursor.execute(query, (status, start_time))
        records = cursor.fetchall()
        
        results = [{k: v for k, v in record.items()} for record in records]
        return results
    except Exception as e:
        logger.error(f"Anomali sorgulama hatası: {e}")
        raise HTTPException(status_code=500, detail="Anomali verileri sorgulanırken hata oluştu.")
    finally:
        conn.close()