# ISS Konum Takibi ve Yörünge Periyodu Analizi

**Canlı Uygulama:** https://iss-konum-takibi.streamlit.app/

Necmettin Erbakan Üniversitesi — Havacılık ve Uzay Mühendisliği  
**İleri Programlama (Python) Dönem Projesi** — Hızır Kaan Erkan (`24030101003`)

## Amaç
Uluslararası Uzay İstasyonu'nun (ISS) canlı konum ve TLE verilerini `wheretheiss.at` (yedek `open-notify.org`) REST API üzerinden çekerek 24 saatlik yer izini (ground track) görselleştirmek, SciPy (`interp1d` ve `root_scalar` / `brentq`) ile ekvator geçişlerini bularak yörünge periyodunu ve batıya boylam kaymasını hesaplayıp Kepler'in 3. Yasası ile doğrulamaktır.

## Örnek 24 Saatlik Analiz Bulguları
* **Enlem Sınırları:** `-51.79°` ile `+51.79°` arasında salınım (15 kuzey tepe noktası, ortalama tepe-tepe periyodu `92.786 dk`).
* **Batıya Boylam Kayması:** SciPy `brentq` ile 15 ekvator geçişi tespit edildi; tur başına ortalama `23.593°` batıya kayma.
* **Kepler Karşılaştırması:** Ortalama `422.83 km` irtifada gözlenen periyot `92.839 ± 0.0002 dk`, Kepler'in 3. Yasası teorik değeri `92.882 dk` (bağıl hata `%0.046`).

## Dosya Yapısı
* `app.py`: Etkileşimli Streamlit ve Plotly web arayüzü.
* `iss_core.py`: API sorgusu, TLE/SGP4 veri üretimi, `ISSTracker` sınıfı ve SciPy analiz motoru.
* `requirements.txt`: Gerekli Python paketleri.
* `README.md`: Proje özeti ve çalıştırma adımları.

## Yerel Çalıştırma
```bash
pip install -r requirements.txt
streamlit run app.py
```
