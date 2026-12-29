# ISS Konum Takibi ve Yörünge Periyodu Analizi

Necmettin Erbakan Üniversitesi — Havacılık ve Uzay Mühendisliği  
**İleri Programlama (Python) Dönem Projesi** — Hızır Kaan Erkan (`24030101003`)

## Amaç
Uluslararası Uzay İstasyonu'nun (ISS) canlı konum ve TLE verilerini `wheretheiss.at` (yedek `open-notify.org`) REST API üzerinden çekerek 24 saatlik yer izini (ground track) görselleştirmek, SciPy (`interp1d` + `root_scalar/brentq`) ile ekvator geçişlerini bularak yörünge periyodunu ve batıya boylam kaymasını hesaplayıp Kepler'in 3. Yasası ile doğrulamaktır.

## Yerel Çalıştırma
```bash
pip install -r requirements.txt
streamlit run app.py
$utf8 = New-Object System.Text.UTF8Encoding $false

[System.IO.File]::WriteAllText((Join-Path $PWD "README.md"), @'
# ISS Konum Takibi ve Yörünge Periyodu Analizi

Necmettin Erbakan Üniversitesi — Havacılık ve Uzay Mühendisliği  
**İleri Programlama (Python) Dönem Projesi** — Hızır Kaan Erkan (`24030101003`)

## Amaç
Uluslararası Uzay İstasyonu'nun (ISS) canlı konum ve TLE verilerini `wheretheiss.at` (yedek `open-notify.org`) REST API üzerinden çekerek 24 saatlik yer izini (ground track) görselleştirmek, SciPy (`interp1d` + `root_scalar/brentq`) ile ekvator geçişlerini bularak yörünge periyodunu ve batıya boylam kaymasını hesaplayıp Kepler'in 3. Yasası ile doğrulamaktır.

## Yerel Çalıştırma

    pip install -r requirements.txt
    streamlit run app.py