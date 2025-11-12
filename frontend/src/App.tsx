import React from 'react';
import './App.css';
import AirQualityMap from './components/AirQualityMap'; 

function App() {
  return (
    <div className="App">
      <header className="App-header">
        <h1>🌍 Hava Kalitesi İzleme Platformu (Kartaca Projesi)</h1>
      </header>
      
      <main style={{ padding: '20px' }}>
        <h2>Kirlilik Seviyeleri Haritası</h2>
        <p>Dünya Haritası üzerinde mock veriler ile anlık PM2.5 seviyeleri gösterilmektedir.</p>
        
        {/* Harita Bileşeni */}
        <AirQualityMap />

        <section style={{ marginTop: '40px', borderTop: '1px solid #ccc', paddingTop: '20px' }}>
            <h3>Anlık Uyarılar ve Detaylı Analizler</h3>
            <p>Anomali uyarıları ve zaman serisi grafikleri bu bölümde yer alacaktır (İleride eklenecek).</p>
        </section>

      </main>
    </div>
  );
}

export default App;