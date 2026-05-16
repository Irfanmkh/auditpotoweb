import streamlit as st
import pandas as pd
from io import BytesIO
from datetime import datetime

# --- KONFIGURASI HALAMAN ---
st.set_page_config(
    page_title="OmniAudit AI | Price & Stock Synchronizer", 
    page_icon="⚖️", 
    layout="wide"
)

# --- CUSTOM CSS UNTUK TAMPILAN USER-FRIENDLY & PREMIUM ---
st.markdown("""
    <style>
    .main-title {
        font-size: 32px;
        font-weight: bold;
        color: #1E3A8A;
        margin-bottom: 5px;
    }
    .sub-title {
        font-size: 16px;
        color: #4B5563;
        margin-bottom: 25px;
    }
    .section-card {
        background-color: #F3F4F6;
        padding: 20px;
        border-radius: 10px;
        margin-bottom: 20px;
        border-left: 5px solid #1E3A8A;
    }
    </style>
""", unsafe_allow_html=True)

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

# --- HEADER APLIKASI ---
st.markdown("<div class='main-title'>⚖️ Price & Stock Auditor Pro</div>", unsafe_allow_html=True)
st.markdown("<div class='sub-title'>Sistem Otomatisasi Audit Sinkronisasi Harga dan Stok Antara Data Internal vs Marketplace</div>", unsafe_allow_html=True)

st.divider()

# --- INPUT DATA: UNGGAH FILE ---
st.subheader("1. Unggah Berkas Excel")
c1, c2 = st.columns(2)

df_i = None
df_m = None

with c1:
    st.markdown("<div class='section-card'><strong>📂 DATA INTERNAL (Patokan Utama)</strong>", unsafe_allow_html=True)
    f_int = st.file_uploader("Pilih file Excel database internal Anda:", type=['xlsx'], key="internal_upload")
    if f_int:
        xl_i = pd.ExcelFile(f_int)
        s_i = st.selectbox("Pilih Sheet Internal:", xl_i.sheet_names)
        df_i = xl_i.parse(s_i)
        df_i.columns = df_i.columns.str.strip()
    st.markdown("</div>", unsafe_allow_html=True)

with c2:
    st.markdown("<div class='section-card'><strong>🏪 DATA MARKETPLACE (Target Audit)</strong>", unsafe_allow_html=True)
    f_mkt = st.file_uploader("Pilih file Excel hasil download dari Marketplace:", type=['xlsx'], key="mkt_upload")
    if f_mkt:
        xl_m = pd.ExcelFile(f_mkt)
        s_m = st.selectbox("Pilih Sheet Marketplace:", xl_m.sheet_names)
        df_m = xl_m.parse(s_m)
        df_m.columns = df_m.columns.str.strip()
    st.markdown("</div>", unsafe_allow_html=True)

# --- PROSES AUDIT JIKA KEDUANYA ADA ---
if df_i is not None and df_m is not None:
    st.markdown("---")
    st.subheader("2. Pemetaan Kolom Data")
    st.info("Cocokkan nama kolom yang ada di dalam Excel Anda agar sistem tidak salah membaca data.")
    
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("**Konfigurasi Kolom Internal:**")
        k_i = st.selectbox("Kolom Kunci (SKU) Internal", df_i.columns)
        p_i = st.selectbox("Kolom Harga Patokan Internal", df_i.columns)
        s_i_col = st.selectbox("Kolom Stok Patokan Internal", df_i.columns)
    with col_b:
        st.markdown("**Konfigurasi Kolom Marketplace:**")
        k_m = st.selectbox("Kolom Kunci (SKU) Marketplace", df_m.columns)
        p_m = st.selectbox("Kolom Harga Aktif Marketplace", df_m.columns)
        s_m_col = st.selectbox("Kolom Stok Aktif Marketplace", df_m.columns)

    st.markdown("---")
    st.subheader("3. Eksekusi Sinkronisasi")
    
    if st.button("🚀 Jalankan Audit Sinkronisasi", use_container_width=True):
        bar_sync = st.progress(0)
        status_sync = st.empty()
        
        # Bangun Referensi Data Internal untuk Pencarian Cepat
        ref_data = {}
        for _, row in df_i.iterrows():
            sku_clean = normalize_val(row[k_i])
            if sku_clean:
                ref_data[sku_clean] = {
                    'price': normalize_val(row[p_i]), 
                    'stock': normalize_val(row[s_i_col])
                }
        
        results_p, results_s = [], []
        total_m = len(df_m)
        
        # Proses Perbandingan Data
        for i, row in df_m.iterrows():
            sku_m_clean = normalize_val(row[k_m])
            mkt_p = normalize_val(row[p_m])
            mkt_s = normalize_val(row[s_m_col])
            
            if sku_m_clean in ref_data:
                int_p = ref_data[sku_m_clean]['price']
                int_s = ref_data[sku_m_clean]['stock']
                
                # Jika sesuai tulis "Sesuai", jika beda masukkan angka internalnya langsung
                results_p.append("Sesuai" if mkt_p == int_p else int_p)
                results_s.append("Sesuai" if mkt_s == int_s else int_s)
            else:
                results_p.append("SKU Tidak Ditemukan")
                results_s.append("SKU Tidak Ditemukan")
            
            bar_sync.progress((i + 1) / total_m)
            status_sync.text(f"Memeriksa baris data ke-{i+1} dari {total_m}...")

        # Menambahkan Kolom Hasil ke DataFrame Utama
        df_m['Audit_Harga_Internal'] = results_p
        df_m['Audit_Stok_Internal'] = results_s
        
        # Cari SKU Internal yang belum ter-upload ke Marketplace
        try:
            df_i[s_i_col] = pd.to_numeric(df_i[s_i_col], errors='coerce').fillna(0)
            sku_int_ready = {normalize_val(s) for s in df_i[df_i[s_i_col] > 0][k_i]}
        except:
            sku_int_ready = {normalize_val(s) for s in df_i[k_i]}
            
        sku_mkt_now = {normalize_val(s) for s in df_m[k_m]}
        missing = sku_int_ready - sku_mkt_now
        df_missing = df_i[df_i[k_i].apply(normalize_val).isin(missing)]

        # Mendapatkan indeks posisi kolom untuk conditional formatting
        col_idx_audit_p = df_m.columns.get_loc('Audit_Harga_Internal')
        col_idx_audit_s = df_m.columns.get_loc('Audit_Stok_Internal')
        max_row = len(df_m)

        # Penamaan file otomatis berdasarkan waktu eksploitasi audit
        ts = datetime.now().strftime('%d%m%Y_%H%M%S')
        nama_file_lokal = f"Hasil_Audit_Harga_Stok_{ts}.xlsx"
        nama_file_missing = f"Daftar_SKU_Belum_Upload_{ts}.xlsx"

        # --- EKSPOR 1: LANGSUNG SAVE EXCEL HASIL AUDIT KE LOKAL HARDDISK ---
        with pd.ExcelWriter(nama_file_lokal, engine='xlsxwriter') as writer_lokal:
            df_m.to_excel(writer_lokal, index=False, sheet_name='Hasil_Audit')
            
            wb_l = writer_lokal.book
            ws_l = writer_lokal.sheets['Hasil_Audit']
            
            # Format warna merah lembut profesional untuk sel yang berbeda
            fmt_l = wb_l.add_format({
                'bg_color': '#FFC7CE',
                'font_color': '#9C0006'
            })
            
            # Warnai jika isi sel BUKAN string "Sesuai"
            ws_l.conditional_format(1, col_idx_audit_p, max_row, col_idx_audit_p, {
                'type': 'cell', 'operator': 'notEqual', 'value': '"Sesuai"', 'format': fmt_l
            })
            ws_l.conditional_format(1, col_idx_audit_s, max_row, col_idx_audit_s, {
                'type': 'cell', 'operator': 'notEqual', 'value': '"Sesuai"', 'format': fmt_l
            })

        # --- EKSPOR 2: LANGSUNG SAVE EXCEL DATA MISSING KE LOKAL HARDDISK ---
        with pd.ExcelWriter(nama_file_missing, engine='xlsxwriter') as writer_missing:
            df_missing.to_excel(writer_missing, index=False, sheet_name='Belum_Upload')

        status_sync.empty()
        bar_sync.empty()
        
        # Pemberitahuan lokasi file tersimpan secara lokal
        st.success("🎯 Proses Audit Selesai!")
        st.info(f"💾 **File Tersimpan di Folder Aplikasi:**\n1. Laporan Audit: `{nama_file_lokal}`\n2. Laporan Belum Upload: `{nama_file_missing}`")

        # --- TAMPILAN INTERAKTIF HASIL AUDIT ---
        tab1, tab2 = st.tabs(["📊 Hasil Analisis Selisih Data", "⚠️ Daftar SKU Belum Upload"])
        
        with tab1:
            st.markdown("### Ringkasan Selisih")
            st.dataframe(df_m, use_container_width=True)
            
            # Opsi Download cadangan via browser jika dibutuhkan
            out1 = BytesIO()
            with pd.ExcelWriter(out1, engine='xlsxwriter') as wr:
                df_m.to_excel(wr, index=False, sheet_name='Hasil_Audit')
                wb = wr.book; ws = wr.sheets['Hasil_Audit']
                fmt = wb.add_format({'bg_color': '#FFC7CE', 'font_color': '#9C0006'})
                ws.conditional_format(1, col_idx_audit_p, max_row, col_idx_audit_p, {'type': 'cell', 'operator': 'notEqual', 'value': '"Sesuai"', 'format': fmt})
                ws.conditional_format(1, col_idx_audit_s, max_row, col_idx_audit_s, {'type': 'cell', 'operator': 'notEqual', 'value': '"Sesuai"', 'format': fmt})
                
            st.download_button(
                label="📥 Download Salinan Hasil Audit (Excel)",
                data=out1.getvalue(),
                file_name=nama_file_lokal,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )
            
        with tab2:
            st.markdown("### SKU internal yang aktif (stok > 0) namun belum terdaftar di toko online Anda:")
            st.dataframe(df_missing, use_container_width=True)
            
            out2 = BytesIO()
            with pd.ExcelWriter(out2, engine='xlsxwriter') as wr: 
                df_missing.to_excel(wr, index=False, sheet_name='Belum_Upload')
                
            st.download_button(
                label="📥 Download Salinan Daftar SKU Belum Upload (Excel)",
                data=out2.getvalue(),
                file_name=nama_file_missing,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )
else:
    # Tampilan Panduan Halaman Utama
    st.info("💡 **Panduan Penggunaan:** Unggah berkas Excel database stok internal Anda di kolom kiri, dan Excel ekspor dari marketplace Anda di kolom kanan untuk mulai membandingkan.")