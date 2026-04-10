import streamlit as st
import pandas as pd
import cv2
import numpy as np
import requests
import os
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO

# --- SETTING PAGE ---
st.set_page_config(page_title="AI Photo Auditor Web", page_icon="📸")

# --- LOGIKA AUDIT (Tetap Sama) ---
def process_audit_logic(url):
    if pd.isna(url) or str(url).strip() == "": return "No Link"
    try:
        resp = requests.get(url, timeout=10)
        img_array = np.array(bytearray(resp.content), dtype=np.uint8)
        img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
        if img is None: return "Link Error"
        h, w, _ = img.shape
        corner_sample = img[10:50, 10:50]
        if np.mean(cv2.cvtColor(corner_sample, cv2.COLOR_BGR2GRAY)) < 15:
            return "LAMA (Polos)"
        bottom_strip = img[h-25:h, :]
        hsv_bottom = cv2.cvtColor(bottom_strip, cv2.COLOR_BGR2HSV)
        mask_red = cv2.inRange(hsv_bottom, (0, 70, 50), (10, 255, 255)) | \
                   cv2.inRange(hsv_bottom, (170, 70, 50), (180, 255, 255))
        top_left = img[10:int(h*0.15), 10:int(w*0.3)]
        edges = cv2.Canny(cv2.GaussianBlur(top_left, (3,3), 0), 50, 150)
        if np.sum(mask_red) > 1000 or np.sum(edges) > 1500:
            return "UPDATE (Ber-Frame)"
        return "LAMA (Polos)"
    except: return "Error Connection"

# --- UI STREAMLIT ---
st.title("📸 E-Commerce Photo Auditor (Web Version)")
st.markdown("Automate your product photo audit with AI. Upload Excel and get results instantly.")
st.info("⚠️ **Free Version:** Maksimal 100 data per proses. Untuk kuota lebih besar, hubungi admin.")
st.divider()

uploaded_file = st.file_uploader("Choose your Bulk Excel file", type=['xlsx', 'xls'])

if uploaded_file is not None:
    df = pd.read_excel(uploaded_file)
    df.columns = df.columns.str.strip()
    jumlah_data = len(df)
    
    # 1. CEK LIMIT 100 DATA
    if jumlah_data > 100:
        st.error(f"❌ Terdeteksi {jumlah_data} data. Versi gratis hanya mendukung maksimal 100 data.")
        st.warning("Silakan kurangi baris di Excel kamu atau hubungi WhatsApp Admin untuk upgrade ke Pro.")
        st.button("🚀 Mulai Audit (Disabled)", disabled=True)
    
    # 2. JIKA DATA AMAN (<= 100)
    else:
        target_col = 'Foto Produk1' 
        
        if target_col in df.columns:
            if st.button("🚀 Start Audit"):
                urls = df[target_col].tolist()
                total = len(urls)
                results = [None] * total
                
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                # Turbo Processing
                with ThreadPoolExecutor(max_workers=10) as executor:
                    future_to_index = {executor.submit(process_audit_logic, url): i for i, url in enumerate(urls)}
                    count = 0
                    for future in future_to_index:
                        index = future_to_index[future]
                        results[index] = future.result()
                        count += 1
                        progress_bar.progress(count / total)
                        status_text.text(f"Processing: {count} / {total}")
                
                df['Status_Audit'] = results
                
                # --- SUMMARY DASHBOARD ---
                st.success("Audit Completed!")
                col1, col2, col3 = st.columns(3)
                col1.metric("Total Data", total)
                col2.metric("Updated", len(df[df['Status_Audit']=="UPDATE (Ber-Frame)"]))
                col3.metric("Need Update", len(df[df['Status_Audit']=="LAMA (Polos)"]))
                
                # --- DOWNLOAD BUTTON ---
                ts = datetime.now().strftime("%Y%m%d_%H%M")
                output_name = f"AUDIT_RESULT_{ts}.xlsx"
                
                output = BytesIO()
                with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                    df.to_excel(writer, index=False)
                processed_data = output.getvalue()
                
                st.download_button(
                    label="📥 Download Result Excel",
                    data=processed_data,
                    file_name=output_name,
                    mime="application/vnd.ms-excel"
                )
        else:
            st.error(f"Column '{target_col}' not found in the uploaded file.")