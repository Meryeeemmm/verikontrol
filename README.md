````markdown
# JSON Kontrol Aracı (veri.py)

Bu proje, JSON veya CSV dosyalarındaki verileri kontrol edip hataları tespit eden, model tabanlı özetleme ve atıf tespiti yapan bir Python uygulamasıdır. Aynı zamanda verileri işleme sırasında ilerleme durumunu gösterir ve işlem tamamlandığında e-posta bildirimi gönderebilir.

---

## Özellikler

- JSON ve CSV dosyalarını yükleyebilir.
- Veri kayıtlarının `ID`, uzunluk ve köşeli parantez kullanımı gibi temel kontrollerini yapar.
- Model tabanlı kontroller:
  - `full_answer` alanında başlık tespiti
  - Atıf ve uyumsuz içerik tespiti
- Gemini API kullanarak metinleri parçalara bölüp özetleme.
- İşlem sırasında durdurma, devam etme ve bitirme seçenekleri.
- İşlenen verileri ve hataları ayrı JSON dosyalarına kaydetme.
- İşlem tamamlandığında veya bitirildiğinde e-posta bildirimi.
- Dark Mode temalı Tkinter arayüzü.
- Windows uyku modunu engelleme desteği.

---

## Gereksinimler

- Python 3.11+
- Aşağıdaki Python kütüphaneleri:
  - `tkinter`
  - `threading`
  - `json`
  - `time`
  - `google-generativeai`
  - `os`
  - `csv`
  - `sys`
  - `smtplib`
  - `ctypes`
  - `logging`
  - `grpc`
  - `email`
  - `dotenv`
  - `datetime`

Kütüphaneleri yüklemek için:

```bash
pip install google-generativeai python-dotenv
````

> Not: Tkinter Python ile birlikte gelir, ayrıca `grpc` ve `logging` standart kütüphanedendir.

---

## Kurulum

1. Bu depoyu klonlayın:

```bash
git clone https://github.com/Meryeeemmm/verikontrol.git
cd verikontrol
```

2. `.env` dosyası oluşturun ve gerekli API ve e-posta bilgilerini ekleyin:

```env
# ---------------- GEMINI API KEYLERI ----------------
API_KEY1=your_gemini_api_key_here
API_KEY2=your_second_gemini_api_key_here #keyler çoğaltılabilir

# ---------------- MAIL AYARLARI ----------------
SENDER_EMAIL= #buraya gönderen e-posta adresi
RECEIVER_EMAIL= #buraya bildirimlerin gönderileceği e-posta adresi
EMAIL_PASSWORD= #buraya gönderen e-posta adresinin şifresi
SMTP_SERVER= #buraya SMTP sunucusu adresi, örneğin: smtp.gmail.com
SMTP_PORT= #buraya SMTP sunucusu portu, örneğin: 587
```

---

## Kullanım

1. Uygulamayı başlatın:

```bash
python veri.py
```

2. Arayüz üzerinden:

   * **📂 Dosya Yükle**: JSON veya CSV dosyasını seçin.
   * **▶ Başlat**: İşlem başlat.
   * **⏸ Durdur**: İşlemi durdur.
   * **⏩ Devam Et**: Durdurulan işleme devam et.
   * **🛑 Bitir**: İşlemi bitir ve e-posta bildirimi gönder.
   * **💾 Kaydet**: İşlenen verileri ve hataları kaydet.

---

## Çıktılar

* `temiz_veriler_<timestamp>.json`: Sorunsuz veriler.
* `hatalar_<timestamp>.json`: Hatalı veya uyarı veren veriler.

---

## API ve Model Bilgisi

* Google Generative AI Gemini 2.5 kullanılır.
* Metinler parçalara bölünerek özetlenir (`MAX_PARCA_UZUNLUK = 2000`).
* Maksimum deneme sayısı `MAX_RETRIES = 3`.
* İstekler arası bekleme `REQUEST_DELAY = 1.5` saniye.

---
Kodlar deneme aşamasındadır.
