import React, { useState, useEffect } from 'react';
import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import axios from 'axios';
import * as L from 'leaflet';

// API URL'si, dışarıdan erişilebilen port ve sorgu endpoint'i
const API_URL = "http://localhost:8000/api/v1/data/query"; 

// --- 1. Veri Tipi Tanımlama ---
interface AirQualityData {
    time: string;
    latitude: number;
    longitude: number;
    pm25: number;
    pm10: number;
    is_anomaly: boolean;
    anomaly_type: string | null;
}

// --- 2. Leaflet Varsayılan İkon Düzeltmesi ---
// Leaflet, varsayılan ikonu bulamayınca hata verdiği için bu düzeltme yapılır.
const DefaultIcon = L.icon({
    iconRetinaUrl: 'https://unpkg.com/leaflet@1.7.1/dist/images/marker-icon-2x.png',
    iconUrl: 'https://unpkg.com/leaflet@1.7.1/dist/images/marker-icon.png',
    shadowUrl: 'https://unpkg.com/leaflet@1.7.1/dist/images/marker-shadow.png',
    iconSize: [25, 41],
    iconAnchor: [12, 41],
});

// AQI değerine göre renk döndüren basit bir fonksiyon
const getAqiColor = (pm25: number): string => {
    if (pm25 > 75) return 'red'; // Tehlikeli (Anomali eşiği)
    if (pm25 > 50) return 'orange'; // Sağlıksız
    if (pm25 > 25) return 'yellow'; // Orta
    return 'green'; // İyi
};

const AirQualityMap: React.FC = () => {
    const [data, setData] = useState<AirQualityData[]>([]);

    useEffect(() => {
        const fetchData = async () => {
            try {
                // Gerçek API'ye bağlanma ve veri çekme
                const response = await axios.get(API_URL, {
                    params: {
                        // Sorgu parametreleri (tüm DB'deki son 50 kaydı getirecektir)
                        latitude: 38.0, 
                        longitude: 27.5,
                        radius_km: 1000 // Geniş bir yarıçap (tüm mock verileri kapsar)
                    }
                });

                setData(response.data);

            } catch (error) {
                console.error("API'den veri çekilemedi. Backend'in çalıştığından emin olun.", error);
            }
        };

        fetchData(); // İlk çekme
        const interval = setInterval(fetchData, 5000); // Her 5 saniyede bir güncelleme
        return () => clearInterval(interval);
    }, []);

    return (
        <div style={{ height: '70vh', width: '100%', marginBottom: '20px' }}>
            <MapContainer 
                center={[38.0, 27.5]} // Haritanın merkez noktası (Ege Bölgesi)
                zoom={7} 
                scrollWheelZoom={true}
                style={{ height: '100%', width: '100%' }}
            >
                
                {/* OpenStreetMap TileLayer */}
                <TileLayer
                    url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                    attribution='&copy; <a href="http://osm.org/copyright">OpenStreetMap</a> contributors'
                />

                {/* Veri Noktalarını İşleme */}
                {data.map((point, index) => (
                    <Marker 
                        key={index} 
                        position={[point.latitude, point.longitude]}
                        icon={DefaultIcon} 
                    >
                        <Popup>
                            <div>
                                <strong>Zaman:</strong> {new Date(point.time).toLocaleTimeString()}<br />
                                <strong>PM2.5:</strong> {point.pm25} μg/m³<br />
                                <strong>Durum:</strong> <span style={{ color: getAqiColor(point.pm25), fontWeight: 'bold' }}>
                                    {point.is_anomaly ? '!!! ANOMALİ !!!' : 'Normal'}
                                </span>
                            </div>
                        </Popup>
                    </Marker>
                ))}

            </MapContainer>
        </div>
    );
};

export default AirQualityMap;