import time
from datetime import datetime, timezone
import numpy as np
import pandas as pd
import requests
from scipy.interpolate import interp1d
from scipy.optimize import root_scalar
from scipy.signal import find_peaks
from sgp4.api import Satrec, jday


def canli_iss_konumu_cek(timeout=10):
    """wheretheiss.at (birincil) ve open-notify.org (yedek) API'lerinden anlik ISS konumu ceker."""
    birincil_url = "https://api.wheretheiss.at/v1/satellites/25544"
    yedek_url = "http://api.open-notify.org/iss-now.json"

    try:
        resp = requests.get(birincil_url, timeout=timeout)
        resp.raise_for_status()
        d = resp.json()
        return {
            "kaynak": "wheretheiss.at",
            "timestamp": int(d["timestamp"]),
            "latitude": float(d["latitude"]),
            "longitude": float(d["longitude"]),
            "altitude_km": float(d["altitude"]),
            "velocity_kmh": float(d["velocity"]),
            "visibility": d.get("visibility", "bilinmiyor"),
        }
    except Exception:
        try:
            resp = requests.get(yedek_url, timeout=timeout)
            resp.raise_for_status()
            d = resp.json()
            return {
                "kaynak": "open-notify.org",
                "timestamp": int(d["timestamp"]),
                "latitude": float(d["iss_position"]["latitude"]),
                "longitude": float(d["iss_position"]["longitude"]),
                "altitude_km": 420.0,
                "velocity_kmh": 27600.0,
                "visibility": "bilinmiyor",
            }
        except Exception:
            return None


def _teme_to_geodetic(r_teme, v_teme, jd, fr):
    t_ut1 = ((jd - 2451545.0) + fr) / 36525.0
    gmst_sec = (
        67310.54841
        + (876600.0 * 3600.0 + 8640184.812866) * t_ut1
        + 0.093104 * (t_ut1 ** 2)
        - 6.2e-6 * (t_ut1 ** 3)
    )
    theta = np.deg2rad((gmst_sec % 86400.0) / 240.0)

    x, y, z = r_teme
    x_ecef = x * np.cos(theta) + y * np.sin(theta)
    y_ecef = -x * np.sin(theta) + y * np.cos(theta)
    z_ecef = z

    a = 6378.137
    f = 1.0 / 298.257223563
    e2 = 2 * f - f ** 2

    lon_deg = float(np.degrees(np.arctan2(y_ecef, x_ecef)))
    p = float(np.hypot(x_ecef, y_ecef))
    lat = np.arctan2(z_ecef, p * (1.0 - e2))
    alt = 420.0
    for _ in range(5):
        sin_lat = np.sin(lat)
        N = a / np.sqrt(1.0 - e2 * sin_lat ** 2)
        alt = p / np.cos(lat) - N
        lat = np.arctan2(z_ecef, p * (1.0 - e2 * N / (N + alt)))

    return float(np.degrees(lat)), lon_deg, float(alt), float(np.linalg.norm(v_teme)) * 3600.0


def _fiziksel_j2_yedek_uret(baslangic_ts, dakika_sayisi=1440):
    GM, R_EQ, R_MEAN, J2 = 398600.4418, 6378.137, 6371.0, 1.08262668e-3
    OMEGA_E = 2.0 * np.pi / 86164.0905
    a, e, inc = R_MEAN + 418.5, 0.0006, np.radians(51.6416)
    n = np.sqrt(GM / (a ** 3))
    dOmega_dt = -1.5 * n * J2 * (R_EQ / a) ** 2 * np.cos(inc) / (1 - e ** 2) ** 2
    domega_dt = 0.75 * n * J2 * (R_EQ / a) ** 2 * (5 * np.cos(inc) ** 2 - 1) / (1 - e ** 2) ** 2

    t_sec = np.arange(dakika_sayisi, dtype=float) * 60.0
    timestamps = baslangic_ts + t_sec.astype(int)
    M = n * t_sec
    nu = M + 2.0 * e * np.sin(M)
    u = nu + domega_dt * t_sec
    r = a * (1.0 - e ** 2) / (1.0 + e * np.cos(nu))

    lat_rad = np.arcsin(np.sin(inc) * np.sin(u))
    ra_rel = np.arctan2(np.cos(inc) * np.sin(u), np.cos(u))
    lon_rad = ra_rel + (dOmega_dt - OMEGA_E) * t_sec - np.radians(15.0)

    lon_deg = ((np.degrees(lon_rad) + 180.0) % 360.0) - 180.0
    lat_deg = np.degrees(lat_rad)
    f = 1.0 / 298.257223563
    alt_km = r - R_EQ * (1.0 - f * np.sin(lat_rad) ** 2)
    vel_kmh = np.sqrt(GM * (2.0 / r - 1.0 / a)) * 3600.0

    return pd.DataFrame({
        "timestamp": timestamps,
        "datetime_utc": pd.to_datetime(timestamps, unit="s", utc=True).strftime("%Y-%m-%d %H:%M:%S"),
        "latitude": np.round(lat_deg, 5),
        "longitude": np.round(lon_deg, 5),
        "altitude_km": np.round(alt_km, 3),
        "velocity_kmh": np.round(vel_kmh, 2),
    })


def yirmi_dort_saatlik_veri_uret(saat_sayisi=24):
    """Canli TLE + SGP4 ile belirtilen saat uzunlugunda 60 sn adimli ISS verisi uretir."""
    dakika_sayisi = int(saat_sayisi * 60)
    canli = canli_iss_konumu_cek()
    simdi_ts = canli["timestamp"] if canli else int(time.time())

    try:
        tle_resp = requests.get("https://api.wheretheiss.at/v1/satellites/25544/tles", timeout=10)
        tle_resp.raise_for_status()
        tle_json = tle_resp.json()
        sat = Satrec.twoline2rv(tle_json["line1"], tle_json["line2"])

        satirlar = []
        baslangic_ts = simdi_ts - dakika_sayisi * 60
        for i in range(dakika_sayisi):
            ts = baslangic_ts + i * 60
            dt = datetime.fromtimestamp(ts, tz=timezone.utc)
            jd, fr = jday(dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second)
            err_code, r, v = sat.sgp4(jd, fr)
            if err_code == 0:
                lat_d, lon_d, alt_k, vel_k = _teme_to_geodetic(r, v, jd, fr)
                satirlar.append({
                    "timestamp": ts,
                    "datetime_utc": dt.strftime("%Y-%m-%d %H:%M:%S"),
                    "latitude": round(lat_d, 5),
                    "longitude": round(lon_d, 5),
                    "altitude_km": round(alt_k, 3),
                    "velocity_kmh": round(vel_k, 2),
                })

        df = pd.DataFrame(satirlar)
        if len(df) < dakika_sayisi * 0.8:
            raise ValueError("Yetersiz SGP4 kaydi")
        kaynak = "Canli wheretheiss.at TLE + SGP4"
    except Exception:
        df = _fiziksel_j2_yedek_uret(simdi_ts - dakika_sayisi * 60, dakika_sayisi=dakika_sayisi)
        kaynak = "J2 Bozunumlu Fiziksel Yedek Model"

    return df, canli, kaynak


class ISSTracker:
    GM_EARTH = 398600.4418
    R_EARTH_MEAN = 6371.0

    def __init__(self, df):
        self.raw_df = df.copy()
        self.df = None
        self.ascending_nodes = None
        self.peak_idx = None
        self.peak_periods_min = None

    def veri_temizle(self):
        df = self.raw_df.copy()
        sayisal = ["timestamp", "latitude", "longitude", "altitude_km", "velocity_kmh"]
        for col in sayisal:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        df = df.dropna(subset=sayisal)
        df = df[
            df["latitude"].between(-90.0, 90.0)
            & df["longitude"].between(-180.0, 180.0)
            & df["altitude_km"].between(300.0, 500.0)
            & df["velocity_kmh"].between(25000.0, 30000.0)
        ].sort_values("timestamp").drop_duplicates(subset=["timestamp"]).reset_index(drop=True)
        df["elapsed_min"] = (df["timestamp"] - df["timestamp"].iloc[0]) / 60.0
        df["elapsed_hr"] = df["elapsed_min"] / 60.0
        self.df = df
        return self.df

    def surekli_yer_izi_hazirla(self):
        lon = self.df["longitude"].to_numpy()
        lat = self.df["latitude"].to_numpy()
        alt = self.df["altitude_km"].to_numpy()
        atlamalar = np.where(np.abs(np.diff(lon)) > 180.0)[0]
        return (
            np.insert(lon, atlamalar + 1, np.nan),
            np.insert(lat, atlamalar + 1, np.nan),
            np.insert(alt, atlamalar + 1, np.nan),
        )

    def ekvator_gecislerini_bul(self):
        t = self.df["elapsed_min"].to_numpy()
        lat = self.df["latitude"].to_numpy()
        lon_u = np.degrees(np.unwrap(np.radians(self.df["longitude"].to_numpy())))
        f_lat = interp1d(t, lat, kind="cubic")
        f_lon = interp1d(t, lon_u, kind="cubic")

        gecisler = []
        for i in range(len(lat) - 1):
            if lat[i] <= 0.0 and lat[i + 1] > 0.0:
                kok = root_scalar(f_lat, bracket=[t[i], t[i + 1]], method="brentq")
                if kok.converged:
                    t_k = float(kok.root)
                    lon_s = ((float(f_lon(t_k)) + 180.0) % 360.0) - 180.0
                    gecisler.append({
                        "gecis_no": len(gecisler) + 1,
                        "gecis_dk": t_k,
                        "gecis_saat": t_k / 60.0,
                        "boylam_deg": lon_s,
                    })

        nodes = pd.DataFrame(gecisler)
        nodes["periyot_dk"] = nodes["gecis_dk"].diff()
        nodes["batiya_kayma_deg"] = (nodes["boylam_deg"].shift(1) - nodes["boylam_deg"]) % 360.0
        self.ascending_nodes = nodes
        return nodes

    def enlem_tepelerini_bul(self):
        lat = self.df["latitude"].to_numpy()
        t = self.df["elapsed_min"].to_numpy()
        self.peak_idx, _ = find_peaks(lat, distance=60, prominence=30)
        self.peak_periods_min = np.diff(t[self.peak_idx])
        return self.peak_idx, self.peak_periods_min

    def kepler_teorik_periyot(self):
        ort_irtifa = float(self.df["altitude_km"].mean())
        a_km = self.R_EARTH_MEAN + ort_irtifa
        t_sn = 2.0 * np.pi * np.sqrt((a_km ** 3) / self.GM_EARTH)
        return t_sn / 60.0, ort_irtifa