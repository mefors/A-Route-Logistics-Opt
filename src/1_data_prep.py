import pandas as pd
import os

print("Data Preparation")

# Dosya yolları
DATA_DIR = "./data"
OUTPUT_DIR = "./outputs"

os.makedirs(OUTPUT_DIR, exist_ok=True)

try:
    # 1. Veri
    df = pd.read_excel(os.path.join(DATA_DIR, "Desi_talep.xlsx"))
    print(f"Veri başarıyla yüklendi! Toplam satır: {len(df)}")

    # 2. Tarih Sütununu Formatlama
    df['Tarih'] = pd.to_datetime(df['Tarih'])

    # 3. Feature Engineering
    df['Ay'] = df['Tarih'].dt.month
    df['Gun'] = df['Tarih'].dt.day
    df['Haftanin_Gunu'] = df['Tarih'].dt.dayofweek # 0: Pazartesi, 6: Pazar
    df['Hafta_Sonu'] = df['Haftanin_Gunu'].apply(lambda x: 1 if x >= 5 else 0)

    # 4. Rota ID Oluşturma
    df['Rota'] = df['Çıkış Transfer Merkezi'] + "_" + df['Varış Transfer Merkezi']

    # 5. 11 Mayıs - 17 Mayıs 2026 Test Seti
    benzersiz_rotalar = df[['Çıkış Transfer Merkezi', 'Varış Transfer Merkezi', 'Rota']].drop_duplicates()
    
    gelecek_tarihler = pd.date_range(start="2026-05-11", end="2026-05-17")
    gelecek_veri = []

    for tarih in gelecek_tarihler:
        for _, satir in benzersiz_rotalar.iterrows():
            gelecek_veri.append({
                'Çıkış Transfer Merkezi': satir['Çıkış Transfer Merkezi'],
                'Varış Transfer Merkezi': satir['Varış Transfer Merkezi'],
                'Rota': satir['Rota'],
                'Tarih': tarih,
                'Ay': tarih.month,
                'Gun': tarih.day,
                'Haftanin_Gunu': tarih.dayofweek,
                'Hafta_Sonu': 1 if tarih.dayofweek >= 5 else 0
            })
            
    gelecek_df = pd.DataFrame(gelecek_veri)

    # Output save
    df.to_csv(os.path.join(OUTPUT_DIR, "egitim_verisi_islenmis.csv"), index=False)
    gelecek_df.to_csv(os.path.join(OUTPUT_DIR, "tahmin_edilecek_veriler.csv"), index=False)

    print("Feature Engineering tamamlandı")
    print(f"11-17 Mayıs arası tahmin edilecek toplam rota-gün kombinasyonu: {len(gelecek_df)}")
    print("İşlenmiş veriler 'outputs' klasörüne kaydedildi.")

except Exception as e:
    print(f"Hata: {e}")
    print(" 'data' klasörünün içinde 'Desi_talep.xlsx' dosyasının olduğundan emin ol.")