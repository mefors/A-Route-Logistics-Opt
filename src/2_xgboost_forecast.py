import pandas as pd
from xgboost import XGBRegressor
from sklearn.preprocessing import LabelEncoder
import os

print("2.  XGBoost ")

OUTPUT_DIR = "./outputs"

try:
    # 1. Veri
    train_df = pd.read_csv(os.path.join(OUTPUT_DIR, "egitim_verisi_islenmis.csv"))
    future_df = pd.read_csv(os.path.join(OUTPUT_DIR, "tahmin_edilecek_veriler.csv"))

    # 2. Label Encoding
    le = LabelEncoder()
    
    tum_rotalar = pd.concat([train_df['Rota'], future_df['Rota']])
    le.fit(tum_rotalar)

    train_df['Rota_Kod'] = le.transform(train_df['Rota'])
    future_df['Rota_Kod'] = le.transform(future_df['Rota'])

    # 3. Feature ve Target Belirleme
    features = ['Rota_Kod', 'Ay', 'Gun', 'Haftanin_Gunu', 'Hafta_Sonu']
    target = 'Toplam Desi'

    X_train = train_df[features]
    y_train = train_df[target]

    X_future = future_df[features]

    # 4. XGBoost Eğitme
    print("XGBoost modeli eğitiliyor...")
    model = XGBRegressor(
        n_estimators=500,       
        learning_rate=0.05,    
        max_depth=6,            
        random_state=42,
        n_jobs=-1               
    )
    
    # geçmiş verilerle besleme
    model.fit(X_train, y_train)
    print("Model eğitimi başarıyla tamamlandı!")

    # 5. Geleceği Tahmin Etme (11 - 17 Mayıs)
    print("11-17 Mayıs haftası için desi tahminleri hesaplanıyor...")
    tahminler = model.predict(X_future)
    
    # - desi ihtimaline karşı
    tahminler = [max(0, round(t, 2)) for t in tahminler]

    # Tahminleri ekleme
    future_df['Tahmini_Desi'] = tahminler

    # 6. Komitenin İstediği Format
    sonuc_df = future_df[['Çıkış Transfer Merkezi', 'Varış Transfer Merkezi', 'Tarih', 'Tahmini_Desi']]
    
    # Excel olarak export alma
    excel_yolu = os.path.join(OUTPUT_DIR, "11_17_Mayis_Talep_Tahmini.xlsx")
    sonuc_df.to_excel(excel_yolu, index=False)

    print(f"Tahminler başarıyla yapıldı ve komite formatında kaydedildi:")
    print(f"-> {excel_yolu}")

except Exception as e:
    print(f"Hata: {e}")
    print("Lütfen 1. scripti çalıştırdığınızdan ve outputs klasöründe CSV dosyalarının olduğundan emin olun.")