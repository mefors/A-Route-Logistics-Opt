import pandas as pd
import math
import os

print("Greedy")

DATA_DIR = "./data"
OUTPUT_DIR = "./outputs"

# --- 1. Haversine ---
def haversine(lat1, lon1, lat2, lon2):
    R = 6371.0 # Dünya'nın yarıçapı (km)
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

try:
    # --- 2. Veriler ---
    talep_df = pd.read_excel(os.path.join(OUTPUT_DIR, "11_17_Mayis_Talep_Tahmini.xlsx"))
    koordinatlar_df = pd.read_excel(os.path.join(DATA_DIR, "koordinatlar.xlsx"))
    kiralik_df = pd.read_excel(os.path.join(DATA_DIR, "kiralik.xlsx"))
    arac_bilgi_df = pd.read_excel(os.path.join(DATA_DIR, "maliyet.xlsx"))

    # String Temizliği (Whitespace Strip)
    talep_df['Çıkış Transfer Merkezi'] = talep_df['Çıkış Transfer Merkezi'].astype(str).str.strip()
    talep_df['Varış Transfer Merkezi'] = talep_df['Varış Transfer Merkezi'].astype(str).str.strip()
    koordinatlar_df['Transfer Merkezi'] = koordinatlar_df['Transfer Merkezi'].astype(str).str.strip()
    kiralik_df['Çıkış Transfer Merkezi'] = kiralik_df['Çıkış Transfer Merkezi'].astype(str).str.strip()
    kiralik_df['Varış Transfer Merkezi'] = kiralik_df['Varış Transfer Merkezi'].astype(str).str.strip()
    arac_bilgi_df['Araç Adı'] = arac_bilgi_df['Araç Adı'].astype(str).str.strip()

    # Sözlük (Dictionary) formatlarına çevirme (Hızlı arama için)
    coords = {row['Transfer Merkezi']: (row['Enlem'], row['Boylam']) for _, row in koordinatlar_df.iterrows()}
    
    kiralik_dict = {}
    for _, row in kiralik_df.iterrows():
        rota = (row['Çıkış Transfer Merkezi'], row['Varış Transfer Merkezi'])
        if rota not in kiralik_dict:
            kiralik_dict[rota] = []
        kiralik_dict[rota].append({'tur': row['Araç Türü'], 'adet': row['Araç sayısı']})
        
    arac_bilgisi = {}
    for _, row in arac_bilgi_df.iterrows():
        arac_bilgisi[row['Araç Adı']] = {
            'kapasite': row['Kapasite (desi)'],
            'kiralik_sabit': row['Kiralık Araç Günlük Kira (TL)'],
            'kiralik_km': row['Kiralık Araç Kilometre Başına Maliyet (TL)'],
            'spot_sabit': row['Spot Araç Sabit Günlük Maliyet (TL)'],
            'spot_km': row['Spot Kilometre Başına Maliyet (TL)']
        }
        
    max_capacity = max([info['kapasite'] for info in arac_bilgisi.values()])

    # --- 3. Optimizasyon Döngüsü ---
    planlama_listesi = []
    toplam_maliyet = 0.0

    for _, row in talep_df.iterrows():
        cikis = row['Çıkış Transfer Merkezi']
        varis = row['Varış Transfer Merkezi']
        tarih = row['Tarih']
        kalan_desi = row['Tahmini_Desi']

        if kalan_desi <= 0:
            continue # Yük yoksa araç çıkarma

        # GÜVENLİ MESAFE
        if cikis in coords and varis in coords:
            lat1, lon1 = coords[cikis]
            lat2, lon2 = coords[varis]
            mesafe = haversine(lat1, lon1, lat2, lon2)
        else:
            # Eğer komite Excel'de bir şehri tamamen unutmuşsa program çökmesin, Türkiye ortalaması (400km) varsaysın. (KOCAELİ EKSİKLİĞİ İÇİN)
            mesafe = 400.0 

        # A. Önce Sabit Kiralık Araçları Ata
        rota_tuple = (cikis, varis)
        if rota_tuple in kiralik_dict:
            for kiralik in kiralik_dict[rota_tuple]:
                arac_turu = kiralik['tur']
                adet = kiralik['adet']
                
                v_info = arac_bilgisi[arac_turu]
                maliyet = (v_info['kiralik_sabit'] + v_info['kiralik_km'] * mesafe) * adet
                kapasite_toplam = v_info['kapasite'] * adet
                
                tasinan = min(kalan_desi, kapasite_toplam)
                kalan_desi -= tasinan
                kalan_desi = max(0, kalan_desi)
                toplam_maliyet += maliyet
                
                if tasinan > 0: # Boş aracı planlamaya yazma
                    planlama_listesi.append({
                        'Tarih': tarih,
                        'Çıkış Transfer Merkezi': cikis,
                        'Varış Transfer Merkezi': varis,
                        'Araç Türü': arac_turu,
                        'Mülkiyet': 'Kiralık',
                        'Araç Sayısı': adet,
                        'Taşınan Desi': round(tasinan, 2),
                        'Maliyet (TL)': round(maliyet, 2)
                    })

        # B. Kalan Yük İçin Spot Araç Ata (Greedy)
        while kalan_desi > 0:
            best_vehicle = None
            
            if kalan_desi >= max_capacity:
                # Kalan yük çok fazlaysa, en iyi birim maliyetli (Maliyet/Kapasite) aracı seç
                best_ratio = float('inf')
                for v_name, v_info in arac_bilgisi.items():
                    cost = v_info['spot_sabit'] + v_info['spot_km'] * mesafe
                    ratio = cost / v_info['kapasite']
                    if ratio < best_ratio:
                        best_ratio = ratio
                        best_vehicle = v_name
            else:
                # Kalan yük azsa, yükü taşıyabilen "EN UCUZ" spot aracı bul
                best_cost = float('inf')
                for v_name, v_info in arac_bilgisi.items():
                    cost = v_info['spot_sabit'] + v_info['spot_km'] * mesafe
                    if v_info['kapasite'] >= kalan_desi:
                        if cost < best_cost:
                            best_cost = cost
                            best_vehicle = v_name
                
                if best_vehicle is None:
                    best_vehicle = max(arac_bilgisi.keys(), key=lambda k: arac_bilgisi[k]['kapasite'])
            
            # Seçilen spot aracı planlamaya ekle
            v_info = arac_bilgisi[best_vehicle]
            cost = v_info['spot_sabit'] + v_info['spot_km'] * mesafe
            tasinan = min(kalan_desi, v_info['kapasite'])
            
            planlama_listesi.append({
                'Tarih': tarih,
                'Çıkış Transfer Merkezi': cikis,
                'Varış Transfer Merkezi': varis,
                'Araç Türü': best_vehicle,
                'Mülkiyet': 'Spot',
                'Araç Sayısı': 1,
                'Taşınan Desi': round(tasinan, 2),
                'Maliyet (TL)': round(cost, 2)
            })
            
            toplam_maliyet += cost
            kalan_desi -= tasinan
            kalan_desi = max(0, kalan_desi)

    # --- 4. Export ---
    planlama_df = pd.DataFrame(planlama_listesi)
    
    excel_yolu = os.path.join(OUTPUT_DIR, "11_17_Mayis_Arac_Planlamasi.xlsx")
    planlama_df.to_excel(excel_yolu, index=False)

    print("-" * 50)
    print(f"Araç Planlama Raporu Kaydedildi: {excel_yolu}")
    print("-" * 50)
    
    # Formatlı toplam maliyet yazdırma (README dosyası için)
    maliyet_str = f"{toplam_maliyet:,.2f} TL".replace(",", "X").replace(".", ",").replace("X", ".")
    print(f"💰 TOPLAM OPERASYONEL MALİYET: {maliyet_str}")
    print("-" * 50)

except Exception as e:
    print(f"Hata: {e}")