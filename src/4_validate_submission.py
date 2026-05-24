import pandas as pd
import os

print("4. Validasyon Modülü")

OUTPUT_DIR = "./outputs"
DATA_DIR = "./data"

try:
    tahmin_df = pd.read_excel(os.path.join(OUTPUT_DIR, "11_17_Mayis_Talep_Tahmini.xlsx"))
    planlama_df = pd.read_excel(os.path.join(OUTPUT_DIR, "11_17_Mayis_Arac_Planlamasi.xlsx"))
    arac_bilgi_df = pd.read_excel(os.path.join(DATA_DIR, "maliyet.xlsx"))
    
    # 1. Tahmin Satır Sayısı Kontrolü
    assert len(tahmin_df) == 623, f"HATA: Tahmin satır sayısı 623 olmalı, ancak {len(tahmin_df)} bulundu!"
    print("✅ Tahmin satır sayısı (623) doğrulandı.")

    # 2. Maliyet Kontrolü
    toplam_maliyet = planlama_df['Maliyet (TL)'].sum()
    assert toplam_maliyet > 0, "HATA: Toplam maliyet 0 olamaz!"
    print(f"✅ Toplam Maliyet Hesaplandı: {toplam_maliyet:,.2f} TL")

    # 3. Araç Kapasite İhlali Kontrolü (Her satır için)
    kapasiteler = {str(row['Araç Adı']).strip(): float(row['Kapasite (desi)']) for _, row in arac_bilgi_df.iterrows()}
    kapasite_ihlali = False
    for _, row in planlama_df[planlama_df['Araç Türü'] != '-'].iterrows():
        arac_turu = str(row['Araç Türü']).strip()
        tasinan = float(row['Taşınan Desi'])
        if tasinan > kapasiteler.get(arac_turu, float('inf')):
            kapasite_ihlali = True
            print(f"HATA: Kapasite İhlali! {arac_turu} aracı max {kapasiteler[arac_turu]} taşıyabilir, {tasinan} atanmış.")
            break
    assert not kapasite_ihlali, "HATA: Sistemde kapasite ihlali tespit edildi!"
    print("✅ Tüm araç atamalarında kapasite limitlerine uyuldu.")

    # 4. SLA İhlali Kontrolü (Taşınan >= Tahmini)
    agg_plan = planlama_df.groupby(['Tarih', 'Çıkış Transfer Merkezi', 'Varış Transfer Merkezi'])['Taşınan Desi'].sum().reset_index()
    merged = pd.merge(tahmin_df, agg_plan, on=['Tarih', 'Çıkış Transfer Merkezi', 'Varış Transfer Merkezi'], how='left')
    merged['Eksik'] = merged['Tahmini_Desi'] - merged['Taşınan Desi'].fillna(0)
    
    # 0.1 Epsilon toleransı (Ondalık yuvarlama farkları için)
    sla_ihlalleri = merged[merged['Eksik'] > 0.1]
    assert len(sla_ihlalleri) == 0, f"HATA: {len(sla_ihlalleri)} adet rotada SLA ihlali var (Tahmin edilen desi taşınamadı)!"
    print("✅ SLA İhlali Yok (Tüm tahmin edilen talepler planlandı).")

    print("-" * 50)
    print("🏆 BÜTÜN KONTROLLER GEÇİLDİ. DOSYALAR TESLİMATA HAZIR!")
    print("-" * 50)

except Exception as e:
    print(f"Doğrulama Hatası: {e}")