import streamlit as st
import pandas as pd
import cv2
import numpy as np
import requests
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO

# --- KONFIGURASI HALAMAN ---
st.set_page_config(
    page_title="OmniAudit AI | Developed by Irfan", 
    page_icon="🤖", 
    layout="wide"
)

# --- FUNGSI HELPER: NORMALISASI DATA ---
def normalize_val(val):
    """Menghilangkan .0 dan spasi agar perbandingan akurat"""
    if pd.isna(val): return ""
    try:
        if isinstance(val, (int, float)):
            return str(int(val))
        return str(val).strip()
    except:
        return str(val).strip()

# --- LOGIKA AUDIT FOTO (OpenCV) ---
def process_photo_logic(url):
    if pd.isna(url) or str(url).strip() == "": return "No Link"
    try:
        resp = requests.get(url, timeout=10)
        img_array = np.array(bytearray(resp.content), dtype=np.uint8)
        img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
        if img is None: return "Link Error"
        h, w, _ = img.shape
        
        # Deteksi Frame Merah bawah
        bottom_strip = img[h-25:h, :]
        hsv_bottom = cv2.cvtColor(bottom_strip, cv2.COLOR_BGR2HSV)
        mask_red = cv2.inRange(hsv_bottom, (0, 70, 50), (10, 255, 255)) | \
                   cv2.inRange(hsv_bottom, (170, 70, 50), (180, 255, 255))
        
        # Deteksi Branding kiri atas (Edge Detection)
        top_left = img[10:int(h*0.15), 10:int(w*0.3)]
        edges = cv2.Canny(cv2.GaussianBlur(top_left, (3,3), 0), 50, 150)
        
        if np.sum(mask_red) > 1000 or np.sum(edges) > 1500:
            return "UPDATE (Ber-Frame)"
        return "LAMA (Polos)"
    except: return "Error"

# --- SIDEBAR & AKSES DEVELOPER ---
st.sidebar.title("🛠️ Control Panel")
menu = st.sidebar.radio("Pilih Layanan:", ["📸 Audit Foto Produk", "⚖️ Audit Harga & Stok"])

st.sidebar.markdown("---")
st.sidebar.subheader("🔐 Developer Access")
secret_key = st.sidebar.text_input("Admin Key", type="password", help="Masukkan kunci untuk akses unlimited")

# Logika Password
is_admin = False
if secret_key == "irfan-pro-2026": # GANTI PASSWORD RAHASIA KAMU DI SINI
    is_admin = True
    st.sidebar.success("Mode Developer Aktif")
else:
    if secret_key != "":
        st.sidebar.error("Kunci Salah")

st.sidebar.markdown("---")
st.sidebar.write("Developed by **Irfan Maulana Khakiki**")

# --- MODUL PESAN LIMIT ---
def show_limit_error(count):
    st.error(f"Terdeteksi {count} baris data.")
    st.warning("⚠️ **Versi Gratis Terbatas!** Maksimal proses hanya 100 data.")
    st.info("Untuk memproses data Bulk (Ribuan) tanpa batas, silakan hubungi **Developer Irfan** untuk aktivasi versi Enterprise.")

# --- MODUL 1: AUDIT FOTO ---
if menu == "📸 Audit Foto Produk":
    st.title("📸 AI Photo Auditor")
    uploaded_file = st.file_uploader("Upload Excel Marketplace", type=['xlsx'])
    
    if uploaded_file:
        xl = pd.ExcelFile(uploaded_file)
        sheet_name = st.selectbox("Pilih Sheet", xl.sheet_names)
        df = xl.parse(sheet_name)
        df.columns = df.columns.str.strip()
        
        # Cek Limit kecuali Admin
        if len(df) > 100 and not is_admin:
            show_limit_error(len(df))
        else:
            col_target = st.selectbox("Pilih Kolom URL Foto", df.columns)
            if st.button("🚀 Mulai Turbo Audit Foto"):
                bar = st.progress(0)
                status = st.empty()
                urls = df[col_target].tolist()
                results = []
                
                with ThreadPoolExecutor(max_workers=10) as exe:
                    futures = [exe.submit(process_photo_logic, u) for u in urls]
                    for i, f in enumerate(futures):
                        results.append(f.result())
                        bar.progress((i + 1) / len(urls))
                        status.text(f"Memproses foto ke-{i+1} dari {len(urls)}...")
                
                df['Status_Audit_Foto'] = results
                st.success("Audit Foto Selesai!")
                st.dataframe(df)
                
                # Download
                output = BytesIO()
                with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                    df.to_excel(writer, index=False)
                st.download_button("📥 Download Hasil Audit", output.getvalue(), "Hasil_Audit_Foto.xlsx")

# --- MODUL 2: AUDIT HARGA & STOK ---
elif menu == "⚖️ Audit Harga & Stok":
    st.title("⚖️ Price & Stock Auditor")
    c1, c2 = st.columns(2)
    
    with c1:
        f_int = st.file_uploader("1. Data Internal (Patokan)", type=['xlsx'])
        if f_int:
            xl_i = pd.ExcelFile(f_int); s_i = st.selectbox("Sheet Internal", xl_i.sheet_names)
            df_i = xl_i.parse(s_i); df_i.columns = df_i.columns.str.strip()

    with c2:
        f_mkt = st.file_uploader("2. Data Marketplace (Target)", type=['xlsx'])
        if f_mkt:
            xl_m = pd.ExcelFile(f_mkt); s_m = st.selectbox("Sheet Marketplace", xl_m.sheet_names)
            df_m = xl_m.parse(s_m); df_m.columns = df_m.columns.str.strip()
        
    if f_int and f_mkt:
        # Cek Limit kecuali Admin
        if len(df_m) > 100 and not is_admin:
            show_limit_error(len(df_m))
        else:
            st.divider()
            col_a, col_b = st.columns(2)
            with col_a:
                k_i = st.selectbox("SKU Internal", df_i.columns)
                p_i = st.selectbox("Harga Internal", df_i.columns)
                s_i_col = st.selectbox("Stok Internal", df_i.columns)
            with col_b:
                k_m = st.selectbox("SKU Marketplace", df_m.columns)
                p_m = st.selectbox("Harga Marketplace", df_m.columns)
                s_m_col = st.selectbox("Stok Marketplace", df_m.columns)

            if st.button("🚀 Jalankan Audit Sinkronisasi"):
                bar_sync = st.progress(0)
                status_sync = st.empty()
                
                # Build Reference dengan Normalisasi
                ref_data = {}
                for _, row in df_i.iterrows():
                    sku_clean = normalize_val(row[k_i])
                    ref_data[sku_clean] = {'price': normalize_val(row[p_i]), 'stock': normalize_val(row[s_i_col])}
                
                results_p, results_s = [], []
                total_m = len(df_m)
                
                for i, row in df_m.iterrows():
                    sku_m_clean = normalize_val(row[k_m])
                    mkt_p = normalize_val(row[p_m])
                    mkt_s = normalize_val(row[s_m_col])
                    
                    if sku_m_clean in ref_data:
                        int_p = ref_data[sku_m_clean]['price']
                        int_s = ref_data[sku_m_clean]['stock']
                        results_p.append("Sesuai" if mkt_p == int_p else f"Beda (Int: {int_p})")
                        results_s.append("Sesuai" if mkt_s == int_s else f"Beda (Int: {int_s})")
                    else:
                        results_p.append("SKU Tidak Ada di Internal")
                        results_s.append("SKU Tidak Ada di Internal")
                    
                    bar_sync.progress((i + 1) / total_m)
                    status_sync.text(f"Membandingkan baris ke-{i+1} dari {total_m}...")

                df_m['Audit_Harga'] = results_p
                df_m['Audit_Stok'] = results_s
                
                # SKU Belum Upload
                sku_int_ready = {normalize_val(s) for s in df_i[df_i[s_i_col] > 0][k_i]}
                sku_mkt_now = {normalize_val(s) for s in df_m[k_m]}
                missing = sku_int_ready - sku_mkt_now
                df_missing = df_i[df_i[k_i].apply(normalize_val).isin(missing)]

                tab1, tab2 = st.tabs(["📊 Selisih Harga/Stok", "⚠️ SKU Belum Upload"])
                with tab1: 
                    st.dataframe(df_m)
                    out1 = BytesIO()
                    with pd.ExcelWriter(out1, engine='xlsxwriter') as wr: df_m.to_excel(wr, index=False)
                    st.download_button("📥 Download Audit Harga/Stok", out1.getvalue(), "Audit_Harga_Stok.xlsx")
                with tab2: 
                    st.dataframe(df_missing)
                    out2 = BytesIO()
                    with pd.ExcelWriter(out2, engine='xlsxwriter') as wr: df_missing.to_excel(wr, index=False)
                    st.download_button("📥 Download SKU Belum Upload", out2.getvalue(), "SKU_Belum_Upload.xlsx")
                st.success("Audit Selesai!")