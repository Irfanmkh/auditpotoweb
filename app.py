import streamlit as st
import pandas as pd
from io import BytesIO
from datetime import datetime

# --- KONFIGURASI HALAMAN ---
st.set_page_config(
    page_title="Cek Harga & Stock Otomatis | Imaka", 
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- INJEKSI CSS ---
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
    
    /* Header Section */
    .app-header {
        padding: 1.5rem 0 2rem 0;
        border-bottom: 1px solid #E5E7EB;
        margin-bottom: 2rem;
    }
    .app-title {
        font-size: 28px;
        font-weight: 700;
        color: #111827;
        margin: 0 0 8px 0;
        letter-spacing: -0.5px;
    }
    .app-subtitle {
        font-size: 15px;
        color: #6B7280;
        margin: 0;
    }

    /* Card Containers */
    .st-emotion-cache-1104q1n, .st-emotion-cache-16txtl3 {
        padding: 1.5rem;
        background-color: #ffffff;
        border: 1px solid #E5E7EB;
        border-radius: 8px;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
    }
    
    /* Section Titles */
    .section-title {
        font-size: 16px;
        font-weight: 600;
        color: #374151;
        margin-bottom: 1rem;
    }

    /* Override Button Styling */
    .stButton>button {
        background-color: #2563EB;
        color: white;
        font-weight: 500;
        border-radius: 6px;
        padding: 0.5rem 1rem;
        border: none;
        transition: all 0.2s;
    }
    .stButton>button:hover {
        background-color: #1D4ED8;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
    }

    /* Footer */
    .footer-container {
        margin-top: 4rem;
        padding-top: 1.5rem;
        border-top: 1px solid #E5E7EB;
        text-align: center;
    }
    .footer-text {
        font-size: 13px;
        color: #9CA3AF;
    }
    .footer-text a {
        color: #2563EB;
        text-decoration: none;
        font-weight: 500;
    }
    .footer-text a:hover {
        text-decoration: underline;
    }

    /* Hide Streamlit elements */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    </style>
""", unsafe_allow_html=True)

# --- FUNGSI HELPER ---
def normalize_value(val):
    if pd.isna(val): 
        return ""
    try:
        if isinstance(val, (int, float)):
            return str(int(val))
        return str(val).strip()
    except Exception:
        return str(val).strip()

# --- HEADER APP ---
st.markdown("""
    <div class="app-header">
        <h1 class="app-title">Cek Harga & Stock Otomatis</h1>
        <p class="app-subtitle">Automasi pencocokan data e-commerce dari database internal ke laporan marketplace.</p>
    </div>
""", unsafe_allow_html=True)

df_internal = None
df_marketplace = None

# --- TAHAP 1: UPLOAD DATA ---
st.markdown("<div class='section-title'>Tahap 1: Persiapan Data</div>", unsafe_allow_html=True)
col_upload_1, col_upload_2 = st.columns(2)

with col_upload_1:
    with st.container(border=True):
        st.markdown("**Data Internal (Acuan Utama)**")
        st.caption("Unggah file Excel database stok & harga sistem Anda.")
        internal_file = st.file_uploader("Pilih file internal", type=['xlsx'], key="upload_internal", label_visibility="collapsed")
        
        if internal_file:
            excel_internal = pd.ExcelFile(internal_file)
            sheet_internal = st.selectbox("Pilih Sheet Internal:", excel_internal.sheet_names)
            df_internal = excel_internal.parse(sheet_internal)
            df_internal.columns = df_internal.columns.str.strip()

with col_upload_2:
    with st.container(border=True):
        st.markdown("**Data Marketplace (Target Audit)**")
        st.caption("Unggah file Excel laporan yang diunduh dari seller center.")
        marketplace_file = st.file_uploader("Pilih file marketplace", type=['xlsx'], key="upload_marketplace", label_visibility="collapsed")
        
        if marketplace_file:
            excel_marketplace = pd.ExcelFile(marketplace_file)
            sheet_marketplace = st.selectbox("Pilih Sheet Marketplace:", excel_marketplace.sheet_names)
            df_marketplace = excel_marketplace.parse(sheet_marketplace)
            df_marketplace.columns = df_marketplace.columns.str.strip()

# --- TAHAP 2 & 3: PEMETAAN & EKSEKUSI ---
if df_internal is not None and df_marketplace is not None:
    st.markdown("<br><div class='section-title'>Tahap 2: Pemetaan Kolom Referensi</div>", unsafe_allow_html=True)
    
    with st.container(border=True):
        map_col_1, map_col_2 = st.columns(2)
        with map_col_1:
            st.markdown("**Konfigurasi Internal**")
            key_internal = st.selectbox("Kolom SKU", df_internal.columns, key="k_int")
            price_internal = st.selectbox("Kolom Harga", df_internal.columns, key="p_int")
            stock_internal = st.selectbox("Kolom Stok", df_internal.columns, key="s_int")
            
        with map_col_2:
            st.markdown("**Konfigurasi Marketplace**")
            key_marketplace = st.selectbox("Kolom SKU", df_marketplace.columns, key="k_mkt")
            price_marketplace = st.selectbox("Kolom Harga", df_marketplace.columns, key="p_mkt")
            stock_marketplace = st.selectbox("Kolom Stok", df_marketplace.columns, key="s_mkt")

    st.markdown("<br>", unsafe_allow_html=True)
    
    # Tombol Eksekusi
    _, col_btn, _ = st.columns([1, 2, 1])
    with col_btn:
        run_audit = st.button("CEK", use_container_width=True)
    
    if run_audit:
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        # LOGIKA INTI PEMROSESAN (Tidak Dirubah)
        internal_reference = {}
        for _, row in df_internal.iterrows():
            sku_clean = normalize_value(row[key_internal])
            if sku_clean:
                internal_reference[sku_clean] = {
                    'price': normalize_value(row[price_internal]), 
                    'stock': normalize_value(row[stock_internal])
                }
        
        audit_price_results = []
        audit_stock_results = []
        total_rows = len(df_marketplace)
        
        for i, row in df_marketplace.iterrows():
            sku_mkt = normalize_value(row[key_marketplace])
            val_price_mkt = normalize_value(row[price_marketplace])
            val_stock_mkt = normalize_value(row[stock_marketplace])
            
            if sku_mkt in internal_reference:
                ref_price = internal_reference[sku_mkt]['price']
                ref_stock = internal_reference[sku_mkt]['stock']
                
                audit_price_results.append("Sesuai" if val_price_mkt == ref_price else ref_price)
                audit_stock_results.append("Sesuai" if val_stock_mkt == ref_stock else ref_stock)
            else:
                audit_price_results.append("SKU Tidak Ditemukan")
                audit_stock_results.append("SKU Tidak Ditemukan")
            
            progress_bar.progress((i + 1) / total_rows)
            status_text.text(f"Memproses baris {i+1} dari {total_rows}...")

        df_marketplace['Audit_Harga_Internal'] = audit_price_results
        df_marketplace['Audit_Stok_Internal'] = audit_stock_results
        
        try:
            df_internal[stock_internal] = pd.to_numeric(df_internal[stock_internal], errors='coerce').fillna(0)
            active_internal_skus = {normalize_value(s) for s in df_internal[df_internal[stock_internal] > 0][key_internal]}
        except Exception:
            active_internal_skus = {normalize_value(s) for s in df_internal[key_internal]}
            
        marketplace_skus = {normalize_value(s) for s in df_marketplace[key_marketplace]}
        missing_skus = active_internal_skus - marketplace_skus
        df_missing = df_internal[df_internal[key_internal].apply(normalize_value).isin(missing_skus)]

        idx_audit_price = df_marketplace.columns.get_loc('Audit_Harga_Internal')
        idx_audit_stock = df_marketplace.columns.get_loc('Audit_Stok_Internal')
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        file_result_name = f"Hasil_Cek_{timestamp}.xlsx"
        file_missing_name = f"Daftar_SKU_Missing_{timestamp}.xlsx"

        # Export Logic
        with pd.ExcelWriter(file_result_name, engine='xlsxwriter') as writer:
            df_marketplace.to_excel(writer, index=False, sheet_name='Hasil_Cek')
            workbook = writer.book
            worksheet = writer.sheets['Hasil_Cek']
            error_format = workbook.add_format({'bg_color': '#FEE2E2', 'font_color': '#991B1B'})
            worksheet.conditional_format(1, idx_audit_price, total_rows, idx_audit_price, {
                'type': 'cell', 'operator': 'notEqual', 'value': '"Sesuai"', 'format': error_format
            })
            worksheet.conditional_format(1, idx_audit_stock, total_rows, idx_audit_stock, {
                'type': 'cell', 'operator': 'notEqual', 'value': '"Sesuai"', 'format': error_format
            })

        with pd.ExcelWriter(file_missing_name, engine='xlsxwriter') as writer:
            df_missing.to_excel(writer, index=False, sheet_name='Belum_Upload')

        # Clear loading states
        status_text.empty()
        progress_bar.empty()
        
        st.success("Proses audit berhasil diselesaikan.")
        st.divider()

        # --- TAHAP 4: DASHBOARD HASIL ---
        st.markdown("<div class='section-title'>Ringkasan Eksekutif</div>", unsafe_allow_html=True)
        
        # Kalkulasi Metrik
        total_mkt = len(df_marketplace)
        diff_price = sum(1 for x in audit_price_results if x != "Sesuai")
        diff_stock = sum(1 for x in audit_stock_results if x != "Sesuai")
        total_missing = len(df_missing)

        # Tampilan Metrik menggunakan Streamlit Columns
        met1, met2, met3, met4 = st.columns(4)
        met1.metric(label="Total SKU Diperiksa", value=total_mkt)
        met2.metric(label="Selisih Harga", value=diff_price, delta=f"{diff_price} isu", delta_color="inverse")
        met3.metric(label="Selisih Stok", value=diff_stock, delta=f"{diff_stock} isu", delta_color="inverse")
        met4.metric(label="SKU Belum Upload", value=total_missing)

        st.markdown("<br>", unsafe_allow_html=True)

        # Tab Data & Download
        tab_audit, tab_missing = st.tabs(["Laporan Analisis Data", "Daftar SKU Belum Upload"])
        
        with tab_audit:
            st.dataframe(df_marketplace, use_container_width=True, height=400)

            output_audit = BytesIO()
            with pd.ExcelWriter(output_audit, engine='xlsxwriter') as writer:
                # Menggeser tabel ke baris 6 (startrow=5) agar ada ruang ekstra untuk nama Anda
                df_marketplace.to_excel(writer, index=False, sheet_name='Hasil_Cek', startrow=5)
                
                wb = writer.book
                ws = writer.sheets['Hasil_Cek']
                
                # --- 1. DEFINISI FORMAT STYLING ---
                title_fmt = wb.add_format({'bold': True, 'font_size': 14, 'font_color': '#111827'})
                subtitle_fmt = wb.add_format({'font_size': 11, 'font_color': '#6B7280'})
                link_fmt = wb.add_format({'font_size': 11, 'font_color': '#2563EB', 'underline': True}) # Format Hyperlink Biru
                header_fmt = wb.add_format({
                    'bold': True, 
                    'bg_color': '#2563EB',
                    'font_color': 'white', 
                    'border': 1,
                    'valign': 'vcenter'
                })
                error_fmt = wb.add_format({'bg_color': '#FEE2E2', 'font_color': '#991B1B'})
                legend_fmt = wb.add_format({'bg_color': '#FEE2E2', 'font_color': '#991B1B', 'border': 1, 'align': 'center'})

                # --- 2. MENULIS JUDUL, WAKTU, AUTHOR & LEGEND ---
                ws.write('A1', 'Laporan Audit Sinkronisasi Harga & Stok', title_fmt)
                ws.write('A2', f'Dicetak pada: {datetime.now().strftime("%d %b %Y %H:%M")}', subtitle_fmt)
                
                # Menambahkan nama Anda dengan Hyperlink yang mengarah ke imaka.my.id
                ws.write_url('A3', 'https://imaka.my.id', string='Developed By: Irfan Maulana Khakiki', cell_format=link_fmt)
                
                # Menambahkan legend kecil di kanan atas
                ws.write('D3', 'Keterangan:', subtitle_fmt)
                ws.write('E3', 'Selisih Data / Tidak Sesuai', legend_fmt)

                # --- 3. MERAPIKAN HEADER TABEL ---
                # Menimpa header bawaan pandas dengan header yang sudah di-styling (sekarang di index baris ke-5)
                for col_num, value in enumerate(df_marketplace.columns.values):
                    ws.write(5, col_num, value, header_fmt)

                # --- 4. UX IMPROVEMENTS (Lebar Kolom, Freeze Panes, Autofilter) ---
                ws.set_column(0, len(df_marketplace.columns) - 1, 20)
                ws.freeze_panes(6, 0)  # Membekukan mulai baris ke-6
                
                # Menambahkan filter dropdown di header
                ws.autofilter(5, 0, total_rows + 5, len(df_marketplace.columns) - 1)

                # --- 5. CONDITIONAL FORMATTING ---
                # Index baris data dimulai dari index 6 sampai (5 + total_rows)
                start_row = 6
                end_row = 5 + total_rows
                
                ws.conditional_format(start_row, idx_audit_price, end_row, idx_audit_price, {
                    'type': 'cell', 'operator': 'notEqual', 'value': '"Sesuai"', 'format': error_fmt
                })
                ws.conditional_format(start_row, idx_audit_stock, end_row, idx_audit_stock, {
                    'type': 'cell', 'operator': 'notEqual', 'value': '"Sesuai"', 'format': error_fmt
                })
                
            st.download_button(
                label="Download Laporan Audit (.xlsx)",
                data=output_audit.getvalue(),
                file_name=file_result_name,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="btn_dl_audit"
            )
            
        with tab_missing:
            st.dataframe(df_missing, use_container_width=True, height=400)
            
            output_missing = BytesIO()
            with pd.ExcelWriter(output_missing, engine='xlsxwriter') as writer: 
                df_missing.to_excel(writer, index=False, sheet_name='Belum_Upload')
                
            st.download_button(
                label="Download Daftar SKU Missing (.xlsx)",
                data=output_missing.getvalue(),
                file_name=file_missing_name,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="btn_dl_missing"
            )
else:
    st.info("Panduan Penggunaan: Unggah berkas Excel database stok internal Anda di kolom kiri, dan Excel ekspor dari marketplace Anda di kolom kanan untuk mulai membandingkan.")

# --- FOOTER HAK CIPTA ---
st.markdown("""
    <div class="footer-container">
        <p class="footer-text">&copy; 2026 <a href="https://imaka.my.id" target="_blank">Irfan Maulana Khakiki</a>. All rights reserved.</p>
    </div>
""", unsafe_allow_html=True)