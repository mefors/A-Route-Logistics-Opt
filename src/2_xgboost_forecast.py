import pandas as pd
import numpy as np
from xgboost import XGBRegressor
import os

print("2. Makine Öğrenmesi")

OUTPUT_DIR = "./outputs"

try:
    train_df = pd.read_pickle(os.path.join(OUTPUT_DIR, "train_features.pkl"))
    test_df = pd.read_pickle(os.path.join(OUTPUT_DIR, "test_features.pkl"))

    features = [
        'Ay', 'Gun', 'Haftanin_Gunu', 'Hafta_Sonu', 'Rota_Frekans',
        'desi_lag1', 'desi_lag7', 'desi_lag14', 'desi_rolling7_mean', 'desi_rolling7_std', 'rota_cv'
    ]
    
    X_train = train_df[features]
    y_train = train_df['Toplam Desi']

    model = XGBRegressor(
        n_estimators=300, learning_rate=0.05, max_depth=5,
        subsample=0.8, colsample_bytree=0.8,
        objective='reg:squarederror', random_state=42, n_jobs=-1
    )
    model.fit(X_train, y_train)

    print("Recursive")
    test_dates = sorted(test_df['Tarih'].unique())
    
    for current_date in test_dates:
        mask = test_df['Tarih'] == current_date
        X_test_day = test_df.loc[mask, features]
        
        preds = np.maximum(0, model.predict(X_test_day))
        
        dynamic_risk_factor = test_df.loc[mask, 'rota_cv'].fillna(0.3).clip(0.1, 0.8).values
        safety_buffer = test_df.loc[mask, 'desi_rolling7_std'].values * dynamic_risk_factor
        robust_preds = preds + safety_buffer
            
        robust_preds = np.round(robust_preds, 2)
        test_df.loc[mask, 'Tahmini_Desi'] = robust_preds
        
        next_date = current_date + pd.Timedelta(days=1)
        if next_date in test_dates:
            route_preds = dict(zip(test_df.loc[mask, 'Rota'], preds))
            next_mask = test_df['Tarih'] == next_date
            test_df.loc[next_mask, 'desi_lag1'] = test_df.loc[next_mask, 'Rota'].map(route_preds)
    
    final_output = test_df[['Tarih', 'Çıkış Transfer Merkezi', 'Varış Transfer Merkezi', 'Tahmini_Desi']].copy()
    final_output['Tarih'] = final_output['Tarih'].dt.strftime('%Y-%m-%d')
    
    final_output.rename(columns={
        'Çıkış Transfer Merkezi': 'Çıkış TM',
        'Varış Transfer Merkezi': 'Varış TM',
        'Tahmini_Desi': 'Tahmin Edilen Desi'
    }, inplace=True)
    
    excel_yolu = os.path.join(OUTPUT_DIR, "11_17_Mayis_Talep_Tahmini.xlsx")
    final_output.to_excel(excel_yolu, index=False)

    print("-" * 50)
    print(f"Satır Sayısı: {len(final_output)}")
    print("-" * 50)

except Exception as e:
    print(f"Hata: {e}")
