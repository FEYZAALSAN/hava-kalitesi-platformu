# 🌍 Hava Kalitesi İzleme ve Anomali Tespit Platformu

Kartaca Teknik Değerlendirme Projesi

Bu platform, dünya genelinde hava kirlilik verilerini toplayan, işleyen, anomali tespit eden ve görselleştiren web tabanlı bir çözümdür. Sistem, modern mikroservis ve olay tabanlı (event-driven) mimari prensipleriyle tasarlanmıştır.

## 🏗️ Sistem Mimarisi

Proje, üç ana mikroservis ve iki temel altyapı bileşeninden oluşan bir mikroservis mimarisi kullanır:

* **Mimari Tipi:** Microservice (3 Servis)
* **Veri Akışı:** Gerçek zamanlı (Asenkron Kuyruklama)

| Bileşen | Rol | Teknoloji | Bağlantı |
| :--- | :--- | :--- | :--- |
| **Ingestion Service** | REST API, Veri Girişi, Sorgulama | Python (FastAPI) | `localhost:8000` |
| **Processing Service**| Kafka Tüketici, Anomali Tespiti, DB Yazma | Python (Kafka, Psycopg2) | Dahili |
| **Frontend** | Görselleştirme Arayüzü (Harita, Grafikler) | React (Vite, Leaflet) | `localhost:5173` |
| **Kafka** | Mesaj Kuyruklama Sistemi (Asenkron İletişim) | Confluent Kafka | Dahili |
| **PostgreSQL/TimescaleDB** | Zaman Serisi Veritabanı (Veri Depolama) | TimescaleDB (PostgreSQL) | Dahili |

## ⚙️ Teknoloji Seçimleri ve Gerekçeleri

| Kategori | Seçim | Gerekçe |
| :--- | :--- | :--- |
| **Backend** | Python (FastAPI) | Hızlı geliştirme, asenkron çalışma, veri işleme (Pandas vb.) için zengin ekosistem. |
| **Kuyruk** | Apache Kafka (Confluent) | Yüksek hacimli veri akışı, dayanıklılık ve sistem bileşenleri arasında asenkron iletişim sağlar. |
| **Veritabanı** | PostgreSQL (TimescaleDB) | Hava kalitesi verileri doğal olarak zaman serisidir; TimescaleDB ile yüksek performanslı depolama ve sorgulama mümkün olur. |
| **Frontend** | React / Leaflet | Komponent tabanlı hızlı arayüz geliştirme ve coğrafi veriler için hafif, esnek haritalama kütüphanesi. |

## 🚀 Kurulum ve Başlatma

Tüm sistem, **Docker Compose** kullanılarak tek bir komutla ayağa kaldırılabilir.

### Ön Gereksinimler

1.  **Docker Desktop:** Bilgisayarınızda kurulu ve çalışır durumda olmalıdır.
2.  **Git/Bash:** (Opsiyonel: Scriptleri çalıştırmak için gereklidir.)

### Adımlar

1.  **Proje Dizini:** Projenizi güvenilir bir konuma taşıyın (Örn: `C:\Users\SİZİN\_ADINIZ\hava-kalitesi-platformu`).

2.  **Sistemi İnşa Et ve Başlat:** Proje kök dizininde (`hava-kalitesi-platformu`) aşağıdaki komutu çalıştırın. Bu, tüm servisleri (Backend, DB, Kafka, Frontend) inşa edecek ve başlatacaktır:

    ```bash
    docker compose up -d --build
    ```

    > Not: Komutun tamamlanması (özellikle ilk çalıştırmada Python ve Node kütüphanelerinin kurulumu) birkaç dakika sürebilir.

3.  **Başlatmayı Doğrulama:** Tüm konteynerlerin çalıştığını kontrol edin:
    ```bash
    docker ps
    ```

## 📋 Kullanım Rehberi

Sistem başlatıldıktan sonra, veri akışını manuel veya otomatik olarak başlatabilirsiniz.

### 1. Otomatik Veri Akışı ve Anomali Tespiti

Proje, başlangıçta `data_feeder` servisini (test) otomatik olarak çalıştırmak üzere yapılandırılmıştır.

* `data_feeder` servisi, API'ye rastgele NORMAL ve ANOMALİ (PM2.5 > 75 $\text{ug/m}^3$) verileri gönderir.
* Bu veriler, Kafka'dan okunur, işlenir ve PostgreSQL'e yazılır.

**Veri Akışını Manuel Olarak Tekrarlama:**

```bash
docker compose up data_feeder --build --force-recreate