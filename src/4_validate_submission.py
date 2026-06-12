import pandas as pd
import os

print("4. Validasyon Modülü")

OUTPUT_DIR = "./outputs"
DATA_DIR = "./data"

try:
    tahmin_df = pd.read_excel(os.path.join(OUTPUT_DIR, "11_17_Mayis_Talep_Tahmini.xlsx"))
    planlama_df = pd.read_excel(os.path.join(OUTPUT_DIR, "11_17_Mayis_Arac_Planlamasi.xlsx"))
    arac_bilgi_df = pd.read_excel(os.path.join(DATA_DIR, "maliyet.xlsx"))
    
    assert len(tahmin_df) == 623, f"HATA: Tahmin satır sayısı 623 olmalı, ancak {len(tahmin_df)} bulundu!"
    print("✅ Tahmin satır sayısı (623) doğrulandı.")

    toplam_maliyet = planlama_df['Maliyet'].sum()
    assert toplam_maliyet > 0, "HATA: Toplam maliyet 0 olamaz!"
    print(f"✅ Toplam Maliyet Hesaplandı: {toplam_maliyet:,.2f} TL")

    kapasiteler = {str(row['Araç Adı']).strip(): float(row['Kapasite (desi)']) for _, row in arac_bilgi_df.iterrows()}
    kapasite_ihlali = False
    spot_yuzde_10_uyarisi = False
    
    for _, row in planlama_df.iterrows():
        arac_turu = str(row['Araç Tipi']).replace('Kiralık ', '').replace('Spot ', '').strip()
        tasinan = float(row['Atanan Desi'])
        arac_kapasitesi = kapasiteler.get(arac_turu, float('inf'))
        
        if tasinan > arac_kapasitesi:
            kapasite_ihlali = True
            print(f"HATA: Kapasite İhlali! {arac_turu} {arac_kapasitesi} alabilir, {tasinan} atanmış.")
            
        if 'Spot' in str(row['Araç Tipi']) and tasinan > 0 and tasinan < (arac_kapasitesi * 0.10):
            spot_yuzde_10_uyarisi = True
            
    assert not kapasite_ihlali, "HATA: kapasite ihlali tespit edildi!"
    print("✅ Tüm atamalarda Kapasite Limitlerine uyuldu.")

    if spot_yuzde_10_uyarisi:
        print("⚠️ BİLGİ: Bazı spot araçlar %10 doluluk altında yola çıktı (SLA'yı %100 sağlamak için atama yapıldı).")

    # SLA İhlali Kontrolü
    agg_plan = planlama_df.groupby(['Tarih', 'Çıkış TM', 'Varış TM'])['Atanan Desi'].sum().reset_index()
    merged = pd.merge(tahmin_df, agg_plan, on=['Tarih', 'Çıkış TM', 'Varış TM'], how='left')
    merged['Eksik'] = merged['Tahmin Edilen Desi'] - merged['Atanan Desi'].fillna(0)
    
    sla_ihlalleri = merged[merged['Eksik'] > 0.1] # Sadece float küsüratlarına izin var
    assert len(sla_ihlalleri) == 0, f"HATA: {len(sla_ihlalleri)} adet rotada SLA ihlali var!"
    print("✅ SLA İhlali Yok (Tüm talepler %100 oranında araçlara yüklendi).")

    print("-" * 50)
    print("TESLİMATA HAZIR!")
    print("-" * 50)

except Exception as e:
    print(f"Hata: {e}")
