# Takım A Route - TEKNOFEST 2026 Yapay Zeka Destekli Lojistik Optimizasyonu
**V5 (Nihai Sürüm)**

Bu proje, TEKNOFEST 2026 Yapay Zeka Destekli Lojistik Ana Hat Optimizasyonu Yarışması kapsamında **Takım A Route** tarafından geliştirilen karar destek ve optimizasyon sistemidir. Proje, teslimat sürekliliğini (SLA) %100 garanti altına alırken operasyonel maliyetleri matematiksel minimuma indirmeyi hedefler.

## Optimizasyon Sonucu (Yarışma Teslim Çıktısı)
Yönerge gereklilikleri doğrultusunda sistemimizin `11-17 Mayıs 2026` test haftası için hesapladığı ve doğrulama modülünden (`4_validate_submission.py`) geçen toplam operasyonel maliyet aşağıdadır:

* **Toplam Operasyonel Maliyet:** `11.283.675,58 TL`
* **SLA (Hizmet Seviyesi) İhlali:** `Yok (Tüm talepler %100 karşılandı)`
* **Kapasite İhlali:** `Yok`
* **Teslim Edilen Çıktılar:** `11_17_Mayis_Talep_Tahmini.xlsx` ve `11_17_Mayis_Arac_Planlamasi.xlsx` dosyaları repository içerisinde yer almaktadır.

---

## 👥 Takım Üyeleri
* **Mert Öngüç** - Yıldız Teknik Üniversitesi / Kontrol ve Otomasyon Mühendisliği (Sistem Mimarisi & Optimizasyon)
* **Şerife Ören** - Yıldız Teknik Üniversitesi / Endüstri Mühendisliği (Veri Bilimi & Yöneylem Araştırması)

---

## Sistem Mimarisi ve Modüller

Sistemimiz birbirini besleyen 4 ana modülden oluşmaktadır. 10 dakikalık çalışma süresi kısıtını aşmak için Pandas'ın yavaş döngüleri yerine C/C++ hızında çalışan `itertuples()` kullanılarak donanım optimizasyonu sağlanmıştır.

### 1. Veri Ön İşleme Katmanı (`1_data_prep.py`)
* Geçmiş talep verilerinden kayan pencere (rolling window) mantığıyla özellik çıkarımı yapar.
* Test haftasındaki "NaN Veri Sızıntısı (Data Leakage)" problemi, ileri yönlü dondurma (`ffill`) teknikleri ile tamamen kapatılmıştır.

### 2. Makine Öğrenmesi Tahmin Motoru (`2_xgboost_forecast.py`)
* XGBoost (MSE) algoritması kullanılmıştır.
* **Anti-Snowball Döngü:** Recursive tahmin yaparken, modelin kendi kendini şişirmesini engellemek için gelecekteki günlerin `lag1` verisine sadece ham tahminler beslenir.
* **Dinamik CV Risk Tamponu:** Her rotanın kendi oynaklığına (Değişim Katsayısı - CV) göre dinamik bir güvenlik tamponu hesaplanarak tahminlere eklenir. SLA ihlali riski sıfıra indirilir.

### 3. Yöneylem ve Atama Motoru (`3_greedy_optimization.py`)
* **Adil Rekabet & Sunk Cost:** Kiralık araçların sabit maliyetleri batık maliyet kabul edilir. Ancak atama yapılırken Kiralık Aracın *sadece KM maliyeti* ile Spot Aracın *Toplam Maliyeti* yarıştırılır.
* **Matheuristic Bin-Packing:** Kısmi yüklerde spot araç atanırken yerel optimuma (local optimum) takılmamak için `itertools` ile araç kombinasyonları (Örn: 2 Kamyonet vs 1 Hafif Kamyon) mutlak maliyet minimizasyonu için taranır.

### 4. Jüri Otomasyon Doğrulaması (`4_validate_submission.py`)
* Üretilen Excel dosyalarını teslimat formatına, kapasite kısıtlarına ve SLA gereksinimlerine karşı saniyeler içinde denetleyen iç güvenlik modülümüzdür.

---

## Jüri İçin Mimari Kararlar ve Savunma Notları (TTR Varsayımları)

Takımımız, şartnameyi optimize etmek adına aşağıdaki kararları almıştır:

1. **Boş Kiralık Araç Maliyet Yaklaşımı:** Sözleşmeli kiralık araçların rotada talep olmadığı durumlarda (Taşınan = 0) sefere çıkmadığı varsayılmıştır. Bu nedenle faturaya sadece Sunk Cost (Sabit Günlük Kira) yansıtılmış, yakılmayan mazotun (KM Maliyeti) faturası eklenmemiştir. Araçlar Excel'de şeffafça gösterilmektedir.
2. **Pazar Günü P88 SLA Güvencesi:** Geçmiş verilerde Pazar günleri veri gözlem sayısı düşük ve volatilite yüksek olduğundan, modelimiz bu günlerde kısıt ihlalini (Ceza Puanını) önlemek adına matematiksel olarak P88 güven aralığına denk gelen dinamik bir risk tamponu oluşturmuştur.

---

## ⚙️ Kurulum ve Çalıştırma

**Gereksinimler:** Python 3.9+, `pandas`, `numpy`, `xgboost`, `openpyxl`

Sistemi baştan uca çalıştırmak ve nihai Excel çıktılarını (`outputs` klasörüne) üretmek için terminalden sırasıyla aşağıdaki komutları koşturunuz:

```bash
python src/1_data_prep.py
python src/2_xgboost_forecast.py
python src/3_greedy_optimization.py
python src/4_validate_submission.py
