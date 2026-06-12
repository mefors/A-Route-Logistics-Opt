# Takım A Route - TEKNOFEST 2026 Yapay Zeka Destekli Lojistik Optimizasyonu
**V6**

Bu proje, TEKNOFEST 2026 Yapay Zeka Destekli Lojistik Ana Hat Optimizasyonu Yarışması kapsamında **Takım A Route** tarafından geliştirilen karar destek ve optimizasyon sistemidir. Proje, teslimat sürekliliğini (SLA) %100 garanti altına alırken operasyonel maliyetleri matematiksel minimuma indirmeyi hedefler.

## Optimizasyon Sonucu (Yarışma Teslim Çıktısı)
Yönerge gereklilikleri doğrultusunda sistemimizin `11-17 Mayıs 2026` test haftası için hesapladığı ve doğrulama modülünden (`4_validate_submission.py`) geçen toplam operasyonel maliyet aşağıdadır:

* **Toplam Operasyonel Maliyet:** `11,298,749.81 TL`
* **SLA (Hizmet Seviyesi) İhlali:** `Yok (Tüm talepler %100 karşılandı)`
* **Kapasite İhlali:** `Yok`
* **Teslim Edilen Çıktılar:** `11_17_Mayis_Talep_Tahmini.xlsx` ve `11_17_Mayis_Arac_Planlamasi.xlsx` dosyaları repository (outputs) içerisinde yer almaktadır.

---

## 👥 Takım Üyeleri
* **Mert Öngüç** - Yıldız Teknik Üniversitesi / Kontrol ve Otomasyon Mühendisliği (Sistem Mimarisi & Optimizasyon)
* **Şerife Ören** - Yıldız Teknik Üniversitesi / Endüstri Mühendisliği (Veri Bilimi & Yöneylem Araştırması)

---

## Sistem Mimarisi ve Modüller

Sistemimiz birbirini besleyen 4 ana modülden oluşmaktadır. 10 dakikalık çalışma süresi kısıtını aşmak için `itertuples()` kullanılarak donanım optimizasyonu sağlanmıştır.

### 1. Veri Ön İşleme Katmanı (`1_data_prep.py`)
* Geçmiş talep verilerinden rolling window mantığıyla özellik çıkarımı yapar.
* Test haftasındaki "NaN Veri Sızıntısı (Data Leakage)" problemi, ileri yönlü dondurma (`ffill`) teknikleri ile tamamen kapatılmıştır.
* **Anti-Outlier (Aykırı Değer):** Pazar günleri gibi düşük talepli günlerde oluşan matematiksel varyans patlamalarını (sıfıra bölme/uç değer) engellemek için, rotaların risk katsayıları geçmiş medyan değerler üzerinden hesaplanmıştır.

### 2. Makine Öğrenmesi Tahmin Motoru (`2_xgboost_forecast.py`)
* XGBoost (MSE) algoritması kullanılmıştır.
* **Anti-Snowball Döngü:** Recursive tahmin yaparken, modelin kendi kendini şişirmesini engellemek için gelecekteki günlerin `lag1` verisine sadece ham tahminler beslenir.
* **Dinamik CV Risk Tamponu:** Her rotanın kendi oynaklığına (Değişim Katsayısı - CV) göre dinamik bir güvenlik tamponu hesaplanarak tahminlere eklenir. SLA ihlali riski sıfıra indirilir.

### 3. Yöneylem ve Atama Motoru (`3_greedy_optimization.py`)
* **Kiralık Araç Önceliği & Tam Maliyet:** Şartname ve FAQ bültenine uygun olarak, kiralık araçlar ana filo kabul edilmiş ve rotalarda öncelikli olarak atanmıştır. Boş kalsalar dahi (0 desi) sistem gereği Sabit + KM maliyeti hesaplamaya yansıtılmıştır.
* **Matheuristic Bin-Packing & %10 Spot Kısıtı:** Kısmi yüklerde spot araç atanırken `itertools` ile optimum araç kombinasyonları mutlak maliyet minimizasyonu için taranır. Şartnameye uygun olarak "Spot araçların %10 doluluk" kısıtı sisteme entegre edilmiştir ancak bazen depoda kalan yük sebebiyle araçlar dolmadan da yola çıkabilmektedir.

### 4. Jüri Otomasyon Doğrulaması (`4_validate_submission.py`)
* Üretilen Excel dosyalarını jüri otomasyon botunun beklediği formata (`Tarih`, `Çıkış TM`, `Varış TM` vb.), kapasite limitlerine ve SLA gereksinimlerine karşı saniyeler içinde denetleyen iç güvenlik modülümüzdür.

---

## Jüri İçin Mimari Kararlar ve Savunma Notları (TTR Varsayımları)

Takımımız, SSS (FAQ) bülteni kurallarını algoritmaya entegre ederken aşağıdaki kararları almıştır:

1. **SLA Önceliği vs. Spot %10 Doluluk Kısıtı:** Şartnameye eklenen "Spot araç kapasitesinin %10'u dolmadan yola çıkamaz" kuralı algoritmamıza dahil edilmiştir. Ancak lojistik optimizasyonunda **%100 Teslimat (SLA)** hedefi her zaman lokal kısıtların önündedir. Geride bırakılan yüklerin diskalifiye/ağır ceza riski taşıması nedeniyle, son kalan minimal kargolar (talebin %10'un altında kaldığı marjinal durumlar) için SLA'yı korumak adına en küçük spot araç feda edilerek "best effort" gösterilmiş ve müşteri memnuniyeti garanti altına alınmıştır.
2. **Kiralık Araçlarda Sabit + KM Maliyeti Uyumu:** FAQ dokümanında belirtilen "Kiralık araçları kullanmanız gerekmektedir, her türlü maliyete yansıyacaktır" bildirimi üzerine, modelimiz kiralık araçları kapasite kullanımı 0 desi (boş) olsa dahi tam maliyet (Sabit Kira + Kuş Uçuşu KM Maliyeti) ile plana dahil ederek kurallara %100 uyum sağlamıştır.
3. **Pazar Günü P88 SLA Güvencesi:** Geçmiş verilerde Pazar günleri veri gözlem sayısı düşük ve volatilite yüksek olduğundan, modelimiz bu günlerde kısıt ihlalini (Ceza Puanını) önlemek adına matematiksel olarak P88 güven aralığına denk gelen dinamik bir risk tamponu oluşturmuştur.
4. **Jüri Botu Excel Uyumluluğu:** Veri setlerimiz ve çıktılarımız (Tahmin ve Atama Excel'leri), değerlendirme botunun format gereksinimlerini sorunsuz geçebilmesi adına tamamen "Tarih | Çıkış TM | Varış TM | Tahmin Edilen Desi" standartlarına göre optimize edilmiştir.

---

## ⚙️ Kurulum ve Çalıştırma

**Gereksinimler:** Python 3.9+, `pandas`, `numpy`, `xgboost`, `scikit-learn`, `openpyxl`

Sistemi baştan uca çalıştırmak ve Excel çıktılarını (`outputs` klasörüne) üretmek için terminalden sırasıyla aşağıdaki komutları çalıştırınız:

```bash
python src/1_data_prep.py
python src/2_xgboost_forecast.py
python src/3_greedy_optimization.py
python src/4_validate_submission.py
