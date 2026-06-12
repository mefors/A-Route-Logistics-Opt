import pandas as pd
import numpy as np
import os

print("1. Veri Ön İşleme")

DATA_DIR = "./data"
OUTPUT_DIR = "./outputs"

try:
    gecmis_df = pd.read_excel(os.path.join(DATA_DIR, "talep.xlsx"))
    
    for col in ['Çıkış Transfer Merkezi', 'Varış Transfer Merkezi']:
        gecmis_df[col] = gecmis_df[col].astype(str).str.strip()
    gecmis_df['Rota'] = gecmis_df['Çıkış Transfer Merkezi'] + "->" + gecmis_df['Varış Transfer Merkezi']
    gecmis_df['Tarih'] = pd.to_datetime(gecmis_df['Tarih'])

    aktif_rotalar = gecmis_df[['Çıkış Transfer Merkezi', 'Varış Transfer Merkezi', 'Rota']].drop_duplicates()
    hedef_tarihler = pd.date_range(start='2026-05-11', end='2026-05-17')
    
    hedef_sablon = aktif_rotalar.assign(key=1).merge(pd.DataFrame({'Tarih': hedef_tarihler, 'key': 1}), on='key').drop('key', axis=1)
    hedef_sablon['Toplam Desi'] = np.nan

    full_df = pd.concat([gecmis_df, hedef_sablon], ignore_index=True).sort_values(by=['Rota', 'Tarih']).reset_index(drop=True)

    full_df['desi_lag1'] = full_df.groupby('Rota')['Toplam Desi'].shift(1)
    full_df['desi_lag7'] = full_df.groupby('Rota')['Toplam Desi'].shift(7)
    full_df['desi_lag14'] = full_df.groupby('Rota')['Toplam Desi'].shift(14)

    full_df['desi_rolling7_mean'] = full_df.groupby('Rota')['Toplam Desi'].transform(lambda x: x.shift(1).rolling(7, min_periods=1).mean())
    full_df['desi_rolling7_std'] = full_df.groupby('Rota')['Toplam Desi'].transform(lambda x: x.shift(1).rolling(7, min_periods=1).std())
    
    full_df['desi_rolling7_mean'] = full_df.groupby('Rota')['desi_rolling7_mean'].ffill()
    full_df['desi_rolling7_std'] = full_df.groupby('Rota')['desi_rolling7_std'].ffill().fillna(0)
    full_df['rota_cv'] = full_df['desi_rolling7_std'] / (full_df['desi_rolling7_mean'] + 1e-5)

    train_mask = full_df['Toplam Desi'].notnull()
    rota_counts = full_df[train_mask]['Rota'].value_counts().to_dict()
    full_df['Rota_Frekans'] = full_df['Rota'].map(rota_counts)

    full_df['Ay'] = full_df['Tarih'].dt.month
    full_df['Gun'] = full_df['Tarih'].dt.day
    full_df['Haftanin_Gunu'] = full_df['Tarih'].dt.dayofweek
    full_df['Hafta_Sonu'] = full_df['Haftanin_Gunu'].apply(lambda x: 1 if x >= 5 else 0)

    train_processed = full_df[train_mask].dropna(subset=['desi_lag7', 'desi_lag14', 'desi_lag1']).reset_index(drop=True)
    test_processed = full_df[~train_mask].reset_index(drop=True)

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    train_processed.to_pickle(os.path.join(OUTPUT_DIR, "train_features.pkl"))
    test_processed.to_pickle(os.path.join(OUTPUT_DIR, "test_features.pkl"))

    print("-" * 50)
    print("Başarılı.")
    print("-" * 50)

except Exception as e:
    print(f"Hata: {e}")
