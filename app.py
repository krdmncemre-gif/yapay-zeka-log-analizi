import streamlit as st
import google.generativeai as genai
import re
import sqlite3
from datetime import datetime

# Sayfa yapılandırması
st.set_page_config(page_title="Yapay Zeka ile Sunucu ve Ağ Arıza Tespiti", layout="centered")

# DB kurulumu
def veritabani_hazirla():
    conn = sqlite3.connect("ariza_gecmisi.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS analizler (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tarih TEXT,
            dosya_adi TEXT,
            hata_ozeti TEXT,
            analiz_raporu TEXT
        )
    """)
    conn.commit()
    conn.close()

# DB insert işlemi
def veritabanina_ekle(dosya_adi, rapor):
    conn = sqlite3.connect("ariza_gecmisi.db")
    cursor = conn.cursor()
    su_an = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
        INSERT INTO analizler (tarih, dosya_adi, hata_ozeti, analiz_raporu)
        VALUES (?, ?, ?, ?)
    """, (su_an, dosya_adi, "Sistem Arızası", rapor))
    conn.commit()
    conn.close()

veritabani_hazirla()

# API Key konfigürasyonu
genai.configure(api_key=st.secrets["GEMINI_API_KEY"])

# Regex ile IP ve e-posta maskeleme
def veriyi_maskele(metin):
    metin = re.sub(r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b', '[IP_GIZLENDI]', metin)
    metin = re.sub(r'[\w\.-]+@[\w\.-]+\.\w+', '[EPOSTA_GIZLENDI]', metin)
    return metin

# Ana arayüz
st.title("Yapay Zeka ile Sunucu ve Ağ Arıza Tespiti")
st.markdown("Bu sistem, yapılandırılmamış log verilerini yerel cihazda maskeleyerek KVKK uyumluluğu sağlar ve LLM tabanlı doğal dil işleme ile arıza kök neden tespiti gerçekleştirir.")
st.divider()

st.subheader("1. Analiz ve Teşhis Modülü")

# Dosya upload
yuklenen_dosya = st.file_uploader("İncelenecek Sistem Log Dosyasını Yükleyiniz (.txt, .log formatında)", type=["txt", "log"])

if yuklenen_dosya is not None:
    ham_veri = yuklenen_dosya.read().decode("utf-8")
    
    # Maskeleme fonksiyonunu çağırma
    maskeli_veri = veriyi_maskele(ham_veri)
    
    with st.expander("Siber Güvenlik Filtresi Çıktısını İncele"):
        st.code(maskeli_veri, language="text")
        
    st.info("Hassas sistem verileri yerelde maskelendi. Güvenli içerik Gemini altyapısı ile analiz ediliyor...")
    
    try:
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        # Model prompt ayarı
        prompt = f"""Bir bilgisayar ve ağ mühendisi olarak aşağıdaki sunucu log dosyasını incele. 
        Sorunun kaynağını teknik bir dille teşhis et ve sistemin yeniden çalışması için uygulanması gereken çözüm adımlarını hiyerarşik bir sırayla açıkla.
        
        Log Verisi: 
        {maskeli_veri}"""
        
        cevap = model.generate_content(prompt)
        
        st.success("Log Analizi Başarıyla Sonuçlandı.")
        st.markdown(cevap.text)
        
        # Sonucu veritabanına kaydetme
        veritabanina_ekle(yuklenen_dosya.name, cevap.text)
        
        # Çıktı indirme
        st.download_button(
            label="Analiz Raporunu İndir (.txt)",
            data=cevap.text,
            file_name=f"Analiz_{yuklenen_dosya.name}.txt"
        )
        
    except Exception as e:
        st.error(f"Sunucu Haberleşme Hatası: {e}")

st.divider()

st.subheader("2. Sistem Arşivi ve Veritabanı Kayıtları")
st.markdown("Önceki oturumlarda işlenen ve veritabanına kaydedilen log analizleri:")

# Geçmiş analizleri DB'den çekme
conn = sqlite3.connect("ariza_gecmisi.db")
cursor = conn.cursor()
cursor.execute("SELECT id, tarih, dosya_adi, analiz_raporu FROM analizler ORDER BY id DESC LIMIT 5")
gecmis_kayitlar = cursor.fetchall()
conn.close()

if gecmis_kayitlar:
    for kayit in gecmis_kayitlar:
        with st.expander(f"Kayıt Tarihi: {kayit[1]} | Dosya Adı: {kayit[2]}"):
            st.markdown(kayit[3])
else:
    st.info("Veritabanı arşivinde mevcut bir analiz kaydı bulunmuyor.")
