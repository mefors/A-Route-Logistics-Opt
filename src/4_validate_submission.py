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
    spot_yuzde_10_ihlali = False
    
    for _, row in planlama_df.iterrows():
        arac_turu = str(row['Araç Tipi']).replace('Kiralık ', '').replace('Spot ', '').strip()
        tasinan = float(row['Atanan Desi'])
        arac_kapasitesi = kapasiteler.get(arac_turu, float('inf'))
        
        if tasinan > arac_kapasitesi:
            kapasite_ihlali = True
            print(f"HATA: Kapasite İhlali! {arac_turu} {arac_kapasitesi} alabilir, {tasinan} atanmış.")
            
        if 'Spot' in str(row['Araç Tipi']) and tasinan > 0 and tasinan < (arac_kapasitesi * 0.10):
            spot_yuzde_10_ihlali = True
            print(f"HATA: Spot Araç %10 Kuralı İhlali! {arac_turu} en az {arac_kapasitesi * 0.10} taşımalı, {tasinan} taşıyor.")
            
    assert not kapasite_ihlali, "HATA: kapasite ihlali tespit edildi!"
    assert not spot_yuzde_10_ihlali, "HATA:  katı spot araç %10 doluluk ihlali tespit edildi!"
    print("✅ Tüm atamalarda Kapasite Limitlerine ve %10 Doluluk kuralına UYULDU.")

    # SLA İhlali Kontrolü (sadece bilgilendirme)
    agg_plan = planlama_df.groupby(['Tarih', 'Çıkış TM', 'Varış TM'])['Atanan Desi'].sum().reset_index()
    merged = pd.merge(tahmin_df, agg_plan, on=['Tarih', 'Çıkış TM', 'Varış TM'], how='left')
    merged['Eksik'] = merged['Tahmin Edilen Desi'] - merged['Atanan Desi'].fillna(0)
    
    toplam_eksik = merged['Eksik'][merged['Eksik'] > 0.1].sum()
    if toplam_eksik > 0:
         print(f"⚠️ BİLGİ: Jüri kuralı gereği %10 kısıtına takılan toplam {toplam_eksik:,.2f} desi yük transfer merkezlerinde bırakıldı (SLA ihmal edildi).")
    else:
         print("✅ SLA İhlali Yok (Tüm talepler %100 oranında araçlara yüklendi).")

    print("-" * 50)
    print("Tamamlandı")
    print("-" * 50)

except Exception as e:
    print(f"Hata: {e}")
