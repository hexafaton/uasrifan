"""Dashboard Saham BBCA - UAS Visualisasi Data
Moch. Rif'an Fatoni (231101037)
Jalankan: streamlit run app.py
"""
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

FOLDER = Path(__file__).parent
BIRU, ORANYE, HIJAU, MERAH, ABU = "#257de0", "#f47230", "#00b894", "#ec4647", "#9c9c9c"
NAMA_BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]

st.set_page_config(page_title="Dashboard Saham BBCA", page_icon="📈", layout="wide")


# ---------- Data ----------
@st.cache_data
def muat():
    data = pd.read_csv(FOLDER / "bbca_bersih.csv", parse_dates=["Date"])
    return data, pd.read_csv(FOLDER / "hasil_model.csv"), pd.read_csv(FOLDER / "prediksi_uji.csv", parse_dates=["Date"])


def angka(x, desimal=0):
    """Format angka gaya Indonesia: 1.234,5"""
    return f"{x:,.{desimal}f}".replace(",", "#").replace(".", ",").replace("#", ".")


def rapikan(fig, judul, x, y, tinggi=380):
    fig.update_layout(title=judul, xaxis_title=x, yaxis_title=y, height=tinggi, template="plotly_white",
                      separators=",.", margin=dict(l=10, r=10, t=70, b=10),
                      legend=dict(orientation="h", y=1.0, yanchor="bottom", x=0))
    return fig


df, hasil, prediksi = muat()
awal_data, akhir_data = df["Date"].min().date(), df["Date"].max().date()

# ---------- Filter ----------
st.sidebar.header("Filter")
pilihan = st.sidebar.selectbox("Periode", ["Seluruh data", "1 tahun terakhir", "Sejak puncak (23-09-2024)", "Pilih tanggal sendiri"])
mulai, selesai = awal_data, akhir_data
if pilihan == "1 tahun terakhir":
    mulai = (df["Date"].max() - pd.DateOffset(years=1)).date()
elif pilihan == "Sejak puncak (23-09-2024)":
    mulai = df.loc[df["Close"].idxmax(), "Date"].date()
elif pilihan == "Pilih tanggal sendiri":
    rentang = st.sidebar.date_input("Rentang tanggal", (awal_data, akhir_data), awal_data, akhir_data, format="DD/MM/YYYY")
    if len(rentang) != 2:
        st.info("Pilih tanggal awal dan tanggal akhir.")
        st.stop()
    mulai, selesai = rentang
bentuk = st.sidebar.radio("Bentuk grafik harga", ["Garis", "Candlestick"])
garis_ma = st.sidebar.multiselect("Rata-rata bergerak", ["MA50", "MA200"], ["MA50", "MA200"])
batas = st.sidebar.slider("Batas outlier (simpangan baku)", 2.0, 4.0, 3.0, 0.5,
                          help="Hari disebut outlier jika return-nya lebih jauh dari rata-rata daripada batas ini.")
st.sidebar.caption("Sumber: Yahoo Finance (BBCA.JK), harga disesuaikan. Untuk pembelajaran, bukan saran investasi.")

d = df[df["Date"].dt.date.between(mulai, selesai)].copy()
if len(d) < 30:
    st.warning("Rentang terlalu pendek. Pilih minimal 30 hari bursa.")
    st.stop()
d["Outlier"] = d["ZScore"].abs() > batas                              # mengikuti slider
d["Drawdown_Pct"] = (d["Close"] / d["Close"].cummax() - 1) * 100      # dihitung ulang dari puncak pada periode terpilih
out = d[d["Outlier"]]
ret = (d["Close"].iloc[-1] / d["Close"].iloc[0] - 1) * 100
lembah = d.loc[d["Drawdown_Pct"].idxmin()]

# ---------- Judul dan KPI ----------
st.title("Dashboard Saham BBCA 2020–2026")
st.caption(f"Periode {d['Date'].iloc[0]:%d-%m-%Y} s.d. {d['Date'].iloc[-1]:%d-%m-%Y} · {angka(len(d))} hari bursa")
k = st.columns(5)
k[0].metric("Harga akhir", f"Rp{angka(d['Close'].iloc[-1])}")
k[1].metric("Perubahan harga", f"{angka(ret, 1)}%")
k[2].metric("Penurunan terdalam", f"{angka(lembah['Drawdown_Pct'], 1)}%")
k[3].metric("Volatilitas harian", f"{angka(d['Return_Pct'].std(), 2)}%")
k[4].metric("Hari outlier", f"{len(out)}")

# ---------- Insight otomatis ----------
arah_tren = "di atas" if d["Close"].iloc[-1] > d["MA200"].iloc[-1] else "di bawah"
vol_kini = d["Volatilitas20"].iloc[-1]
teks = [f"Harga terendah setelah puncak periode ini adalah **Rp{angka(lembah['Close'])}** pada {lembah['Date']:%d-%m-%Y}, turun {angka(abs(lembah['Drawdown_Pct']), 1)}% dari puncaknya."]
if pd.notna(d["MA200"].iloc[-1]):
    teks.append(f"Pada akhir periode, harga berada **{arah_tren}** rata-rata 200 hari (Rp{angka(d['MA200'].iloc[-1])}).")
if pd.notna(vol_kini):
    status = "di atas ambang waspada 2%" if vol_kini > 2 else "di bawah ambang waspada 2%"
    teks.append(f"Volatilitas 20 hari terakhir {angka(vol_kini, 2)}%, **{status}**.")
if len(out):
    kali = out["Volume"].median() / d.loc[~d["Outlier"], "Volume"].median()
    teks.append(f"Median volume hari outlier **{angka(kali, 1)} kali** hari biasa.")
st.info("**Insight utama**\n\n" + "\n".join(f"- {t}" for t in teks))

tab1, tab2, tab3, tab4 = st.tabs(["Tren harga", "Risiko dan outlier", "Model prediksi", "Data"])

# ---------- Tab 1 ----------
with tab1:
    fig = go.Figure()
    if bentuk == "Garis":
        fig.add_scatter(x=d["Date"], y=d["Close"], name="Harga penutupan", line=dict(color=BIRU, width=1.8))
    else:
        fig.add_candlestick(x=d["Date"], open=d["Open"], high=d["High"], low=d["Low"], close=d["Close"], name="Harga",
                            increasing_line_color=BIRU, decreasing_line_color=MERAH)
    for kolom, nama, warna in [("MA50", "Rata-rata 50 hari", ORANYE), ("MA200", "Rata-rata 200 hari", HIJAU)]:
        if kolom in garis_ma:
            fig.add_scatter(x=d["Date"], y=d[kolom], name=nama, line=dict(color=warna, width=1.8))
    fig.add_scatter(x=out["Date"], y=out["Close"], mode="markers", name="Outlier", customdata=out["Return_Pct"],
                    marker=dict(color="#191919", size=9, symbol="diamond", line=dict(color="white", width=1)),
                    hovertemplate="%{x|%d-%m-%Y}<br>Rp%{y:,.0f}<br>Return %{customdata:.2f}%<extra>Outlier</extra>")
    rapikan(fig, "Harga penutupan dan hari outlier", "Tanggal", "Harga (Rp)", 460)
    fig.update_layout(xaxis_rangeslider_visible=False, yaxis_tickformat=",.0f")
    st.plotly_chart(fig, width="stretch")

    kiri, kanan = st.columns([3, 2])
    # Return tahunan dari hari-hari dalam periode; hari pertama dilewati karena menjadi titik awal
    tahunan = d.iloc[1:].groupby("Tahun")["Return_Pct"].apply(lambda r: ((1 + r.fillna(0) / 100).prod() - 1) * 100)
    fig = go.Figure(go.Bar(x=tahunan.index.astype(str), y=tahunan, text=[f"{angka(v, 1)}%" for v in tahunan], textposition="outside",
                           cliponaxis=False, marker_color=[BIRU if v >= 0 else MERAH for v in tahunan]))
    rapikan(fig, "Return per tahun (hanya hari dalam periode)", "Tahun", "Return (%)")
    fig.update_xaxes(type="category")
    kiri.plotly_chart(fig, width="stretch")
    arah = d["Arah"].value_counts().reindex(["Naik", "Turun", "Tetap"]).fillna(0)
    fig = go.Figure(go.Pie(labels=arah.index, values=arah, hole=.55, sort=False, marker_colors=[BIRU, MERAH, ABU],
                           textinfo="label+percent", showlegend=False))
    kanan.plotly_chart(rapikan(fig, "Komposisi hari naik, turun, tetap", None, None), width="stretch")

# ---------- Tab 2 ----------
with tab2:
    kiri, kanan = st.columns(2)
    fig = go.Figure(go.Histogram(x=d["Return_Pct"], xbins=dict(size=.5), marker_color=BIRU, name="Jumlah hari"))
    m, s = df["Return_Pct"].mean(), df["Return_Pct"].std()
    for b in (m - batas * s, m + batas * s):
        fig.add_vline(x=b, line_dash="dash", line_color=MERAH, annotation_text=f"{angka(b, 1)}%")
    fig.update_layout(bargap=.05)
    kiri.plotly_chart(rapikan(fig, "Distribusi return harian dan batas outlier", "Return harian (%)", "Jumlah hari"), width="stretch")

    fig = go.Figure()
    for nama, q, w in [("Hari biasa", d[~d["Outlier"]], BIRU), ("Outlier", out, ORANYE)]:
        fig.add_scatter(x=q["Volume"] / 1e6, y=q["Return_Pct"], mode="markers", name=nama, customdata=q["Date"].dt.strftime("%d-%m-%Y"),
                        marker=dict(color=w, size=9 if nama == "Outlier" else 6, opacity=.9 if nama == "Outlier" else .4),
                        hovertemplate="%{customdata}<br>Volume %{x:,.0f} juta<br>Return %{y:.2f}%<extra>" + nama + "</extra>")
    fig.update_xaxes(type="log", tickvals=[20, 50, 100, 200, 500, 1000])
    kanan.plotly_chart(rapikan(fig, "Volume dan return harian", "Volume (juta lembar, skala log)", "Return harian (%)"), width="stretch")

    # Heatmap memakai bulan yang terdapat pada periode terpilih
    akhir_bulan = df.set_index("Date")["Close"].resample("ME").last().pct_change().mul(100).dropna()
    b = akhir_bulan[(akhir_bulan.index >= pd.Timestamp(mulai)) & (akhir_bulan.index.to_period("M") <= pd.Timestamp(selesai).to_period("M"))]
    peta = b.to_frame("R").assign(T=b.index.year, B=b.index.month).pivot(index="T", columns="B", values="R").reindex(columns=range(1, 13))
    fig = go.Figure(go.Heatmap(z=peta, x=NAMA_BULAN, y=peta.index.astype(str), zmid=0, zmin=-14, zmax=14, xgap=2, ygap=2,
                               colorscale=[[0, MERAH], [.5, "#efefef"], [1, BIRU]], texttemplate="%{z:.1f}", hoverongaps=False,
                               colorbar_title="Return (%)", hovertemplate="%{x} %{y}: %{z:.1f}%<extra></extra>"))
    rapikan(fig, "Return bulanan (satu bulan penuh, %)", "Bulan", "Tahun", 400)
    fig.update_yaxes(type="category", autorange="reversed")
    st.plotly_chart(fig, width="stretch")

    kiri, kanan = st.columns(2)
    fig = go.Figure(go.Scatter(x=d["Date"], y=d["Volatilitas20"], line=dict(color=BIRU, width=1.8), name="Volatilitas"))
    fig.add_hline(y=2, line_dash="dash", line_color=MERAH, annotation_text="Ambang waspada 2%", annotation_position="top left")
    kiri.plotly_chart(rapikan(fig, "Volatilitas 20 hari", "Tanggal", "Simpangan baku return (%)"), width="stretch")
    fig = go.Figure(go.Scatter(x=d["Date"], y=d["Drawdown_Pct"], fill="tozeroy", line=dict(color=MERAH, width=1.4), name="Drawdown"))
    kanan.plotly_chart(rapikan(fig, "Penurunan dari puncak periode", "Tanggal", "Drawdown (%)"), width="stretch")

# ---------- Tab 3 ----------
with tab3:
    st.markdown("Target model adalah harga penutupan hari berikutnya. **Bagian ini memakai data uji tetap** "
                f"({prediksi['Date'].min():%d-%m-%Y} s.d. {prediksi['Date'].max():%d-%m-%Y}) dan tidak mengikuti filter periode.")
    metode = st.selectbox("Metode yang ditampilkan", ["Huber", "OLS", "Naif"],
                          format_func={"Huber": "Huber Regressor", "OLS": "Regresi linear (OLS)", "Naif": "Tebakan naif (harga besok = hari ini)"}.get)
    fig = go.Figure()
    fig.add_scatter(x=prediksi["Date"], y=prediksi["Aktual"], name="Aktual", line=dict(color="#191919", width=2))
    fig.add_scatter(x=prediksi["Date"], y=prediksi[metode], name="Prediksi", line=dict(color=ORANYE, width=1.6, dash="dot"))
    fig.update_layout(yaxis_tickformat=",.0f")
    st.plotly_chart(rapikan(fig, "Harga aktual dan prediksi untuk hari berikutnya", "Tanggal saat prediksi dibuat", "Harga (Rp)", 420), width="stretch")
    st.dataframe(hasil.rename(columns={"RMSE": "RMSE (Rp)", "MAE": "MAE (Rp)", "R2": "R²", "Error_Maks": "Error terbesar (Rp)"})
                 .style.format({"RMSE (Rp)": lambda v: angka(v, 1), "MAE (Rp)": lambda v: angka(v, 1), "R²": lambda v: angka(v, 4),
                                "Error terbesar (Rp)": lambda v: angka(v, 1)}), hide_index=True, width="stretch")
    st.warning("Huber sedikit lebih baik daripada OLS, tetapi keduanya setara dengan tebakan naif. "
               "R² yang tinggi muncul karena harga dua hari berurutan selalu berdekatan, bukan karena model mampu meramal.")

# ---------- Tab 4 ----------
with tab4:
    tampil = d[["Date", "Open", "High", "Low", "Close", "Volume", "Return_Pct", "Volatilitas20", "Drawdown_Pct", "Outlier"]]
    st.dataframe(tampil, hide_index=True, width="stretch",
                 column_config={"Date": st.column_config.DateColumn("Tanggal", format="DD-MM-YYYY"),
                                **{c: st.column_config.NumberColumn(format="%.0f") for c in ["Open", "High", "Low", "Close"]},
                                **{c: st.column_config.NumberColumn(format="%.2f") for c in ["Return_Pct", "Volatilitas20", "Drawdown_Pct"]}})
    st.download_button("Unduh data periode ini (CSV)", tampil.to_csv(index=False), "bbca_periode_terpilih.csv", "text/csv")
