import pandas as pd
import numpy as np
import math
import os
import itertools

print("3. Yöneylem")

DATA_DIR = "./data"
OUTPUT_DIR = "./outputs"

def haversine(lat1, lon1, lat2, lon2):
    R = 6371.0 
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

try:
    talep_df = pd.read_excel(os.path.join(OUTPUT_DIR, "11_17_Mayis_Talep_Tahmini.xlsx"))
    koordinatlar_df = pd.read_excel(os.path.join(DATA_DIR, "koordinatlar.xlsx"))
    kiralik_df = pd.read_excel(os.path.join(DATA_DIR, "kiralik.xlsx"))
    arac_bilgi_df = pd.read_excel(os.path.join(DATA_DIR, "maliyet.xlsx"))

    talep_df.rename(columns={'Çıkış Transfer Merkezi': 'Cikis', 'Varış Transfer Merkezi': 'Varis', 'Tahmini_Desi': 'Desi'}, inplace=True)
    kiralik_df.rename(columns={'Çıkış Transfer Merkezi': 'Cikis', 'Varış Transfer Merkezi': 'Varis', 'Araç Türü': 'Tur', 'Araç sayısı': 'Adet'}, inplace=True)
    koordinatlar_df.rename(columns={'Transfer Merkezi': 'Transfer_Merkezi'}, inplace=True)
    
    for df in [talep_df, kiralik_df]:
        df['Cikis'] = df['Cikis'].astype(str).str.strip()
        df['Varis'] = df['Varis'].astype(str).str.strip()
        
    koordinatlar_df['Transfer_Merkezi'] = koordinatlar_df['Transfer_Merkezi'].astype(str).str.strip()
    
    coords = {str(row.Transfer_Merkezi): (float(row.Enlem), float(row.Boylam)) for row in koordinatlar_df.itertuples(index=False)}
    coords['Kocaeli'] = (40.7654, 29.9408)
    
    kiralik_dict = {}
    for row in kiralik_df.itertuples(index=False):
        rota = (str(row.Cikis), str(row.Varis))
        if rota not in kiralik_dict:
            kiralik_dict[rota] = []
        kiralik_dict[rota].append({'tur': str(row.Tur).strip(), 'adet': int(row.Adet)})

    arac_bilgisi = {}
    for _, row in arac_bilgi_df.iterrows():
        arac_bilgisi[str(row['Araç Adı']).strip()] = {
            'kapasite': float(row['Kapasite (desi)']),
            'kiralik_sabit': float(row['Kiralık Araç Günlük Kira (TL)']),
            'kiralik_km': float(row['Kiralık Araç Kilometre Başına Maliyet (TL)']),
            'spot_sabit': float(row['Spot Araç Sabit Günlük Maliyet (TL)']),
            'spot_km': float(row['Spot Kilometre Başına Maliyet (TL)'])
        }
    
    arac_isimleri = list(arac_bilgisi.keys())
    en_buyuk_arac = max(arac_isimleri, key=lambda k: arac_bilgisi[k]['kapasite'])
    max_capacity = arac_bilgisi[en_buyuk_arac]['kapasite']

    planlama_listesi = []
    toplam_maliyet = 0.0

    print("Araç atamaları yapılıyor")
    
    for row in talep_df.itertuples(index=False):
        cikis, varis, tarih, kalan_desi = str(row.Cikis), str(row.Varis), row.Tarih, float(row.Desi)
        rota_tuple = (cikis, varis)
        has_kiralik = rota_tuple in kiralik_dict
        
        if cikis in coords and varis in coords:
            lat1, lon1 = coords[cikis]
            lat2, lon2 = coords[varis]
            mesafe = haversine(lat1, lon1, lat2, lon2)
        else:
            raise Exception(f"HATA: {cikis} veya {varis} koordinatı eksik.")

        if kalan_desi <= 0 and not has_kiralik:
            planlama_listesi.append({
                'Tarih': tarih, 'Çıkış Transfer Merkezi': cikis, 'Varış Transfer Merkezi': varis,
                'Araç Türü': '-', 'Mülkiyet': '-', 'Araç Sayısı': 0, 'Taşınan Desi': 0.0, 'Maliyet (TL)': 0.0
            })
            continue

        # 3.1 Kiralık Araç Ataması
        if has_kiralik:
            for kiralik in kiralik_dict[rota_tuple]:
                v_info = arac_bilgisi[kiralik['tur']]
                for _ in range(kiralik['adet']):
                    tasinan = min(kalan_desi, v_info['kapasite']) if kalan_desi > 0 else 0
                    
                    # Boş araca KM maliyeti kesilmez! Yalnızca Sabit Kira.
                    if tasinan > 0:
                        maliyet_bu_arac = v_info['kiralik_sabit'] + (v_info['kiralik_km'] * mesafe)
                    else:
                        maliyet_bu_arac = v_info['kiralik_sabit']
                    
                    planlama_listesi.append({
                        'Tarih': tarih, 'Çıkış Transfer Merkezi': cikis, 'Varış Transfer Merkezi': varis,
                        'Araç Türü': kiralik['tur'], 'Mülkiyet': 'Kiralık', 'Araç Sayısı': 1,
                        'Taşınan Desi': round(tasinan, 2), 'Maliyet (TL)': round(maliyet_bu_arac, 2)
                    })
                    toplam_maliyet += maliyet_bu_arac
                    kalan_desi = max(0, kalan_desi - tasinan)

        # 3.2 Bin-Packing
        while kalan_desi > 1: 
            if kalan_desi >= max_capacity:
                best_combo = [en_buyuk_arac]
            else:
                best_cost = float('inf')
                best_combo = []
                for r in range(1, 3):
                    for combo in itertools.combinations_with_replacement(arac_isimleri, r):
                        cap = sum(arac_bilgisi[v]['kapasite'] for v in combo)
                        if cap >= kalan_desi:
                            cost = sum(arac_bilgisi[v]['spot_sabit'] + arac_bilgisi[v]['spot_km'] * mesafe for v in combo)
                            if cost < best_cost:
                                best_cost = cost
                                best_combo = combo
                                
                if not best_combo:
                    best_combo = [en_buyuk_arac]

            for v_name in best_combo:
                v_info = arac_bilgisi[v_name]
                cost = v_info['spot_sabit'] + v_info['spot_km'] * mesafe
                tasinan = min(kalan_desi, v_info['kapasite'])
                
                planlama_listesi.append({
                    'Tarih': tarih, 'Çıkış Transfer Merkezi': cikis, 'Varış Transfer Merkezi': varis,
                    'Araç Türü': v_name, 'Mülkiyet': 'Spot', 'Araç Sayısı': 1,
                    'Taşınan Desi': round(tasinan, 2), 'Maliyet (TL)': round(cost, 2)
                })
                toplam_maliyet += cost
                kalan_desi = max(0, kalan_desi - tasinan)

    planlama_df = pd.DataFrame(planlama_listesi)
    excel_yolu = os.path.join(OUTPUT_DIR, "11_17_Mayis_Arac_Planlamasi.xlsx")
    planlama_df.to_excel(excel_yolu, index=False)

    print("-" * 50)
    maliyet_str = f"{toplam_maliyet:,.2f} TL".replace(",", "X").replace(".", ",").replace("X", ".")
    print(f"TOPLAM MALİYET: {maliyet_str}")
    print("-" * 50)

except Exception as e:
    print(f"Hata: {e}")