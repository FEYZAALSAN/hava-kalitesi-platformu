import os
import json
import logging
from kafka import KafkaConsumer
import psycopg2
from psycopg2 import extras
import time
import sys

# Logging ayarları
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# --- 1. Ortam Değişkenleri ve Sabitler ---

# PostgreSQL/TimescaleDB Bağlantı Bilgileri (docker-compose'dan geliyor)
POSTGRES_USER = os.getenv('POSTGRES_USER', 'user')
POSTGRES_PASSWORD = os.getenv('POSTGRES_PASSWORD', 'password')
POSTGRES_HOST = os.getenv('POSTGRES_HOST', 'postgres_db')
POSTGRES_DB = os.getenv('POSTGRES_DB', 'air_quality_db')
POSTGRES_PORT = os.getenv('POSTGRES_PORT', '5432')

# Kafka Bilgileri
KAFKA_BROKER = os.getenv('KAFKA_BROKER', 'kafka:29092')
KAFKA_TOPIC_RAW = "raw_air_data"
KAFKA_GROUP_ID = "anomaly-detector-group" 

# --- 2. Veritabanı Bağlantı ve Şema Kurulumu ---

def init_db(max_retries=10):
    """Veritabanına bağlanır ve gerekli tabloları oluşturur/TimescaleDB'yi etkinleştirir."""
    conn = None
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
            logger.info("Veritabanı bağlantısı başarılı.")
            cursor = conn.cursor()
            
            # Tabloları oluşturma
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS air_quality_data (
                    time TIMESTAMP WITH TIME ZONE NOT NULL,
                    latitude DOUBLE PRECISION NOT NULL,
                    longitude DOUBLE PRECISION NOT NULL,
                    pm25 DOUBLE PRECISION,
                    pm10 DOUBLE PRECISION,
                    no2 DOUBLE PRECISION,
                    so2 DOUBLE PRECISION,
                    o3 DOUBLE PRECISION,
                    is_anomaly BOOLEAN DEFAULT FALSE,
                    anomaly_type VARCHAR(50),
                    PRIMARY KEY (time, latitude, longitude)
                );
            """)
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS alerts (
                    alert_id SERIAL PRIMARY KEY,
                    time TIMESTAMP WITH TIME ZONE NOT NULL,
                    latitude DOUBLE PRECISION NOT NULL,
                    longitude DOUBLE PRECISION NOT NULL,
                    pollutant VARCHAR(10),
                    value DOUBLE PRECISION,
                    reason TEXT,
                    status VARCHAR(20) DEFAULT 'ACTIVE'
                );
            """)
            
            # TimescaleDB Hypertable'ı etkinleştirme
            try:
                cursor.execute("SELECT create_hypertable('air_quality_data', 'time', if_not_exists => TRUE);")
                logger.info("air_quality_data hypertable olarak ayarlandı.")
            except Exception as e:
                if 'already a hypertable' not in str(e) and 'function create_hypertable' not in str(e):
                    logger.warning(f"Hypertable etkinleştirme hatası (TimescaleDB kurulu olmayabilir/Yoksayılıyor): {e}")

            conn.commit()
            cursor.close()
            return conn
            
        except Exception as e:
            retries += 1
            logger.error(f"Veritabanı bağlantısı/kurulumu başarısız, tekrar deneniyor ({retries}/{max_retries}): {e}")
            time.sleep(5)
            
    logger.error("Veritabanı bağlantı denemeleri başarısız oldu. Programdan çıkılıyor.")
    sys.exit(1)

# --- 3. Veri İşleme ve Yazma Fonksiyonları ---

def write_data_to_db(db_conn, data_list):
    """İşlenmiş veri listesini air_quality_data tablosuna yazar."""
    if not data_list:
        return
    
    insert_query = """
        INSERT INTO air_quality_data (time, latitude, longitude, pm25, pm10, no2, so2, o3, is_anomaly, anomaly_type)
        VALUES %s
        ON CONFLICT (time, latitude, longitude) DO NOTHING;
    """
    values = [(
        d.get('timestamp'), d.get('latitude'), d.get('longitude'), d.get('pm25'), 
        d.get('pm10'), d.get('no2'), d.get('so2'), d.get('o3'), d.get('is_anomaly', False),
        d.get('anomaly_type', None)
    ) for d in data_list]
    
    try:
        cursor = db_conn.cursor()
        extras.execute_values(cursor, insert_query, values)
        db_conn.commit()
        logger.info(f"{len(data_list)} adet işlenmiş veri başarıyla DB'ye yazıldı.")
        cursor.close()
    except Exception as e:
        logger.error(f"Veritabanına yazma hatası: {e}")
        db_conn.rollback()

# --- 4. Ana Akış ve Kafka Tüketici (BEKLEME VE ZAMAN AŞIMI DÜZELTİLDİ) ---

def start_consumer(db_conn, max_retries=20, wait_seconds=5): 
    """Kafka'dan veri okur ve işler."""
    
    consumer = None
    retries = 0
    
    # Kafka hazır olana kadar bekleme döngüsü
    while retries < max_retries:
        try:
            # ZAMAN AŞIMLARI: Heartbeat ve Session Timeout uzatıldı
            consumer = KafkaConsumer(
                KAFKA_TOPIC_RAW,
                bootstrap_servers=[KAFKA_BROKER],
                auto_offset_reset='earliest', 
                enable_auto_commit=True,
                group_id=KAFKA_GROUP_ID,
                value_deserializer=lambda x: json.loads(x.decode('utf-8')),
                api_version=(0, 10, 1), 
                client_id="processing-service-consumer",
                session_timeout_ms=30000,   
                heartbeat_interval_ms=10000 
            )
            logger.info(f"Kafka Consumer başarıyla başlatıldı, Topic: {KAFKA_TOPIC_RAW}")
            break 
        
        except Exception as e:
            retries += 1
            logger.error(f"Kafka bağlantısı başarısız, tekrar deneniyor ({retries}/{max_retries}): {e}")
            if retries == max_retries:
                logger.error("Kafka bağlantı denemeleri başarısız oldu. Programdan çıkılıyor.")
                sys.exit(1)
            time.sleep(wait_seconds)
    
    if consumer is None:
        return
        
    # --- Ana Veri İşleme Döngüsü ---
    buffer = []
    logger.info("Veri akışı bekleniyor...")
    
    for message in consumer:
        processed_data = message.value

        # **********************************************
        # *** ANOMALİ TESPİT MANTIĞI (Basit Threshold) ***
        # **********************************************
        
        # Tehlikeli seviye (örnek): PM2.5 > 75 ug/m3 kabul edildi.
        pm25_value = processed_data.get('pm25')
        
        if pm25_value and pm25_value > 75.0:
            processed_data['is_anomaly'] = True
            processed_data['anomaly_type'] = 'WHO_Threshold_PM25'
            logger.warning(f"ANOMALİ TESPİT EDİLDİ: Konum ({processed_data['latitude']:.2f}, {processed_data['longitude']:.2f}), PM2.5: {pm25_value}")
        else:
            processed_data['is_anomaly'] = False
            processed_data['anomaly_type'] = None
            
        buffer.append(processed_data)
        
        # Her 10 mesajda bir DB'ye yaz (Batch yazma)
        if len(buffer) >= 10:
            write_data_to_db(db_conn, buffer)
            buffer = []

def main():
    # 1. Veritabanı bağlantısı kurulur ve şema hazırlanır
    db_conn = init_db()
    
    # 2. Kafka Consumer başlatılır (Bekleme mekanizması ile)
    start_consumer(db_conn)

if __name__ == "__main__":
    main()