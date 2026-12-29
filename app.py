import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from iss_core import ISSTracker, yirmi_dort_saatlik_veri_uret

st.set_page_config(
    page_title="ISS Konum Takibi | Yörünge Analizi",
    page_icon="🛰️",
    layout="wide",
)

st.title("🛰️ Uluslararası Uzay İstasyonu (ISS) Konum Takibi ve Yörünge Analizi")
st.caption("Necmettin Erbakan Üniversitesi — Havacılık ve Uzay Mühendisliği | Hızır Kaan Erkan (24030101003)")

with st.sidebar:
    st.header("Kontrol Paneli")
    saat_penceresi = st.slider("Analiz Süresi (Saat)", min_value=6, max_value=24, value=24, step=6)
    zaman_serisi_saat = st.slider("Zaman Serisi Görünümü (İlk N Saat)", min_value=3, max_value=12, value=8)
    yer_istasyonu_lat = st.number_input("Yer İstasyonu Enlem (°)", value=37.87, format="%.2f")
    yer_istasyonu_lon = st.number_input("Yer İstasyonu Boylam (°)", value=32.49, format="%.2f")
    if st.button("🔄 Canlı Veriyi Yenile", use_container_width=True):
        st.cache_data.clear()


@st.cache_data(ttl=120, show_spinner="Canlı ISS telemetrisi ve SGP4 yörüngesi hesaplanıyor...")
def veri_yukle(saat):
    return yirmi_dort_saatlik_veri_uret(saat_sayisi=saat)


df_ham, canli, kaynak_notu = veri_yukle(saat_penceresi)
tracker = ISSTracker(df_ham)
df = tracker.veri_temizle()
nodes_df = tracker.ekvator_gecislerini_bul()
tepe_idx, tepe_periyotlar = tracker.enlem_tepelerini_bul()
t_kepler_dk, ort_irtifa_km = tracker.kepler_teorik_periyot()

periyotlar = nodes_df["periyot_dk"].dropna()
kaymalar = nodes_df["batiya_kayma_deg"].dropna()
ort_periyot = float(periyotlar.mean())
std_periyot = float(periyotlar.std()) if len(periyotlar) > 1 else 0.0
ort_kayma = float(kaymalar.mean())
bagil_hata = abs(ort_periyot - t_kepler_dk) / t_kepler_dk * 100.0

st.info(f"**Veri Kaynağı:** {kaynak_notu} | **Kayıt Sayısı:** {len(df)} satır (60 sn adım)")

c1, c2, c3, c4, c5 = st.columns(5)
if canli:
    c1.metric("Anlık Enlem", f"{canli['latitude']:.2f}°")
    c2.metric("Anlık Boylam", f"{canli['longitude']:.2f}°")
    c3.metric("Anlık İrtifa", f"{canli['altitude_km']:.2f} km")
    c4.metric("Anlık Hız", f"{canli['velocity_kmh']:,.1f} km/saat")
else:
    c1.metric("Son Enlem", f"{df['latitude'].iloc[-1]:.2f}°")
    c2.metric("Son Boylam", f"{df['longitude'].iloc[-1]:.2f}°")
    c3.metric("Ortalama İrtifa", f"{ort_irtifa_km:.2f} km")
    c4.metric("Ortalama Hız", f"{df['velocity_kmh'].mean():,.1f} km/saat")
c5.metric("Yörünge Periyodu", f"{ort_periyot:.3f} dk", delta=f"Kepler farkı: %{bagil_hata:.3f}")

st.subheader("Temel Yörünge Bulguları")
b1, b2, b3 = st.columns(3)
b1.success(
    f"**1. Enlem Sınırları:** `{df['latitude'].min():.2f}°` ile `+{df['latitude'].max():.2f}°` arasında salınım "
    f"({len(tepe_idx)} kuzey tepesi, ort. tepe-tepe süresi **{tepe_periyotlar.mean():.3f} dk**)."
)
b2.success(
    f"**2. Batıya Boylam Kayması:** SciPy `brentq` ile **{len(nodes_df)}** ekvator geçişi tespit edildi; "
    f"her turda ortalama **{ort_kayma:.3f}°** batıya kayma."
)
b3.success(
    f"**3. Kepler'in 3. Yasası:** Gözlenen **{ort_periyot:.3f} ± {std_periyot:.4f} dk** vs "
    f"Kepler teorik **{t_kepler_dk:.3f} dk** (Bağıl hata: **%{bagil_hata:.3f}**)."
)

tab1, tab2, tab3, tab4 = st.tabs([
    "🌍 Grafik 1: Yer İzi (Ground Track)",
    "📈 Grafik 2: Zaman Serisi & Kökler",
    "📊 Grafik 3: Periyot Dağılımı",
    "📋 Ekvator Geçişleri & CSV İndir",
])

with tab1:
    lon_s, lat_s, _ = tracker.surekli_yer_izi_hazirla()
    fig1 = go.Figure()
    fig1.add_trace(go.Scattergeo(
        lon=lon_s, lat=lat_s, mode="lines",
        line=dict(width=1.2, color="rgba(100, 116, 139, 0.55)"),
        name="Sürekli Yer İzi",
    ))
    fig1.add_trace(go.Scattergeo(
        lon=df["longitude"], lat=df["latitude"], mode="markers",
        marker=dict(
            size=5, color=df["altitude_km"], colorscale="Plasma",
            colorbar=dict(title="İrtifa (km)"), opacity=0.88,
        ),
        text=df["datetime_utc"],
        hovertemplate="UTC: %{text}<br>Enlem: %{lat:.2f}°<br>Boylam: %{lon:.2f}°<extra></extra>",
        name="ISS Konumu (İrtifa Skalası)",
    ))
    fig1.add_trace(go.Scattergeo(
        lon=nodes_df["boylam_deg"], lat=[0.0] * len(nodes_df), mode="markers",
        marker=dict(size=9, symbol="diamond", color="#00b4d8", line=dict(width=1, color="black")),
        name="Ekvator Geçişleri (Ascending Nodes)",
    ))
    if canli:
        fig1.add_trace(go.Scattergeo(
            lon=[canli["longitude"]], lat=[canli["latitude"]], mode="markers",
            marker=dict(size=14, symbol="circle", color="#22c55e", line=dict(width=2, color="white")),
            name="Canlı ISS Konumu",
        ))
    fig1.add_trace(go.Scattergeo(
        lon=[yer_istasyonu_lon], lat=[yer_istasyonu_lat], mode="markers",
        marker=dict(size=13, symbol="star", color="#ef4444"),
        name=f"Yer İstasyonu ({yer_istasyonu_lat:.2f}°, {yer_istasyonu_lon:.2f}°)",
    ))
    fig1.update_geos(
        projection_type="equirectangular", showland=True, landcolor="#e6ecf2",
        showocean=True, oceancolor="#f8fafc", showcountries=True, countrycolor="#94a3b8",
        lataxis=dict(showgrid=True, dtick=30), lonaxis=dict(showgrid=True, dtick=30),
    )
    fig1.update_layout(height=540, margin=dict(l=0, r=0, t=30, b=0), legend=dict(orientation="h", y=-0.05))
    st.plotly_chart(fig1, use_container_width=True)

with tab2:
    pencere = df[df["elapsed_hr"] <= zaman_serisi_saat]
    nodes_w = nodes_df[nodes_df["gecis_saat"] <= zaman_serisi_saat]
    tepe_w = tepe_idx[df["elapsed_hr"].iloc[tepe_idx] <= zaman_serisi_saat]

    fig2 = make_subplots(specs=[[{"secondary_y": True}]])
    fig2.add_trace(go.Scatter(
        x=pencere["elapsed_hr"], y=pencere["latitude"], name="Enlem (°)",
        line=dict(color="#1d4ed8", width=2.2),
    ), secondary_y=False)
    fig2.add_trace(go.Scatter(
        x=pencere["elapsed_hr"], y=pencere["altitude_km"], name="İrtifa (km)",
        line=dict(color="#ea580c", width=1.8, dash="dash"),
    ), secondary_y=True)
    fig2.add_trace(go.Scatter(
        x=nodes_w["gecis_saat"], y=[0.0] * len(nodes_w), mode="markers",
        marker=dict(size=10, color="#16a34a", line=dict(width=1, color="black")),
        name="Ekvator Geçişi (brentq Kökü)",
    ), secondary_y=False)
    fig2.add_trace(go.Scatter(
        x=df["elapsed_hr"].iloc[tepe_w], y=df["latitude"].iloc[tepe_w], mode="markers",
        marker=dict(size=10, symbol="triangle-up", color="#dc2626"),
        name="Kuzey Enlem Tepesi (~+51.6°)",
    ), secondary_y=False)
    fig2.update_xaxes(title_text="Geçen Süre (Saat)")
    fig2.update_yaxes(title_text="Enlem (Derece)", secondary_y=False)
    fig2.update_yaxes(title_text="İrtifa (km)", secondary_y=True)
    fig2.update_layout(height=480, hovermode="x unified", legend=dict(orientation="h", y=1.12))
    st.plotly_chart(fig2, use_container_width=True)

with tab3:
    fig3 = make_subplots(rows=1, cols=2, subplot_titles=("Yörünge Periyodu Histogramı", "Kutu Grafiği (Boxplot)"))
    fig3.add_trace(go.Histogram(x=periyotlar, nbinsx=8, name="Tur Periyotları", marker_color="#2563eb"), row=1, col=1)
    fig3.add_vline(x=ort_periyot, line_color="#dc2626", line_width=2, annotation_text=f"Gözlenen: {ort_periyot:.3f} dk", row=1, col=1)
    fig3.add_vline(x=t_kepler_dk, line_color="#16a34a", line_dash="dash", line_width=2, annotation_text=f"Kepler: {t_kepler_dk:.3f} dk", row=1, col=1)
    fig3.add_trace(go.Box(y=periyotlar, name="Turlar", marker_color="#3b82f6"), row=1, col=2)
    fig3.add_hline(y=t_kepler_dk, line_color="#16a34a", line_dash="dash", line_width=2, row=1, col=2)
    fig3.update_xaxes(title_text="Periyot (Dakika)", row=1, col=1)
    fig3.update_yaxes(title_text="Frekans", row=1, col=1)
    fig3.update_yaxes(title_text="Periyot (Dakika)", row=1, col=2)
    fig3.update_layout(height=450, showlegend=False)
    st.plotly_chart(fig3, use_container_width=True)

with tab4:
    st.dataframe(nodes_df.round(3), use_container_width=True)
    csv_bytes = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ iss_flight_data.csv İndir",
        data=csv_bytes,
        file_name="iss_flight_data.csv",
        mime="text/csv",
    )