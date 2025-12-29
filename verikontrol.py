# veri.py
import tkinter as tk # Tkinter modülünü içe aktar
from tkinter import ttk, filedialog, messagebox # Tkinter bileşenlerini içe aktar
import threading # Çoklu iş parçacığı için threading modülünü içe aktar
import json # JSON işlemleri için json modülünü içe aktar
import time # Zamanlama işlemleri için time modülünü içe aktar
import google.generativeai as genai # Google Generative AI SDK'sını içe aktar
import os # İşletim sistemi işlemleri için os modülünü içe aktar
import csv # CSV işlemleri için csv modülünü içe aktar
import sys # Sistemle ilgili işlemler için sys modülünü içe aktar
import smtplib # E-posta gönderimi için smtplib modülünü içe aktar
import ctypes # Windows uyku modu engelleme için ctypes modülünü içe aktar
import logging # Loglama işlemleri için logging modülünü içe aktar
import grpc  # gRPC loglarını kapatmak için eklendi # gRPC mod
from email.mime.text import MIMEText # E-posta metin içeriği için MIMEText modülünü içe aktar
# E-posta gönderiminde çok parçalı (metin+ek) mesajlar oluşturmak için MIMEMultipart sınıfını içe aktar
from email.mime.multipart import MIMEMultipart # Çok parçalı e-posta mesajları için MIMEMultipart modülünü içe aktar
from dotenv import load_dotenv # .env dosyasını yüklemek için load_dotenv fonksiyonunu içe aktar
from datetime import datetime # Tarih ve saat işlemleri için datetime modülünü içe aktar

# ---------------- Logları Sustur ---------------- #
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"              # TensorFlow loglarını sustur
os.environ["GRPC_VERBOSITY"] = "ERROR"                # gRPC log seviyesini düşür
os.environ["GRPC_CPP_PLUGIN_LOG_LEVEL"] = "ERROR"     # C++ gRPC eklenti loglarını sustur
logging.getLogger("absl").setLevel(logging.ERROR)     # absl loglarını sustur
logging.getLogger("grpc").setLevel(logging.CRITICAL)  # grpc loglarını tamamen kapat

# ---------------- ENV YÜKLE ---------------- #
load_dotenv() # .env dosyasını yükle
API_KEYS = [ 
    os.getenv("API_KEY1"), 
    os.getenv("API_KEY2"),
    os.getenv("API_KEY3")
]

current_key_index = 0 # Geçerli API key indexi
MAX_RETRIES = 3 # Maksimum deneme sayısı
MAX_PARCA_UZUNLUK = 2000 # Parça başına maksimum karakter uzunluğu
REQUEST_DELAY = 1.5  # İstekler arası bekleme

# ---------------- Windows Uyku Modu Engelle ---------------- #
if sys.platform == "win32": 
    ES_CONTINUOUS = 0x80000000
    ES_SYSTEM_REQUIRED = 0x00000001
    ES_DISPLAY_REQUIRED = 0x00000002
    ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED)

# ---------------- E-POSTA AYARLARI ---------------- #
SENDER_EMAIL = os.getenv("SENDER_EMAIL") # Gönderen e-posta adresi
RECEIVER_EMAIL = os.getenv("RECEIVER_EMAIL") # Alıcı e-posta adresi
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD") # E-posta şifresi
SMTP_SERVER = os.getenv("SMTP_SERVER") # SMTP sunucusu
SMTP_PORT = int(os.getenv("SMTP_PORT", 587)) # SMTP portu
 
def mail_gonder(baslik, mesaj): 
    msg = MIMEMultipart() # Çok parçalı e-posta mesajı oluştur
    msg['From'] = SENDER_EMAIL # Gönderen e-posta adresi
    msg['To'] = RECEIVER_EMAIL # Alıcı e-posta adresi
    msg['Subject'] = baslik # E-posta başlığı
    msg.attach(MIMEText(mesaj, 'plain')) # E-posta gövdesi ekle
    try:
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server: # SMTP sunucusuna bağlan
            server.starttls() # TLS başlat
            server.login(SENDER_EMAIL, EMAIL_PASSWORD) # Giriş yap
            server.send_message(msg) # E-postayı gönder
    except Exception: 
        pass  # Mail hataları terminale yazılmasın

# ---------------- LOGGER ---------------- #
def log_terminal(msg): 
    """Sadece sade terminal çıktısı verir."""
    print(msg, flush=True) # Terminale anında yazdır
 
def log_key_change(msg): 
    """Key değişimlerini terminale yaz."""
    print(f"*** {msg} ***", flush=True) # Terminale anında yazdır

# ---------------- KONTROL FONKSİYONLARI ---------------- #
def kontrol_id(veri): 
    if "veri_id" not in veri or not veri["veri_id"]:
        return "ID eksik veya boş"
    return None # ID geçerli

def kontrol_parantez(veri): # Köşeli parantez kontrolü
    issues = [] # Sorunları tutacak liste
    for key in ["base_question", "alt_question1", "alt_question2", "full_answer", "short_answer"]: # Kontrol edilecek anahtarlar
        if key in veri and veri[key]: # Anahtar mevcut ve boş değilse
            if "[" in veri[key] or "]" in veri[key]: # Köşeli parantez kontrolü
                issues.append(f"{key} içinde köşeli parantez var") # Sorun ek
    return issues if issues else None # Sorun yok

def kontrol_uzunluk(veri, min_len=10, max_len=10000): # Uzunluk kontrolü
    issues = [] # Sorunları tutacak liste
    if "full_answer" in veri and veri["full_answer"]: # full_answer mevcut ve boş değilse
        length = len(veri["full_answer"]) # full_answer uzunluğu
        if length < min_len: # Minimum uzunluk kontrolü
            issues.append(f"full_answer çok kısa ({length} karakter)") # Sorun ek
        elif length > max_len: # Maksimum uzunluk kontrolü
            issues.append(f"full_answer çok uzun ({length} karakter)") # Sorun ek
    return issues if issues else None

# ---------------- YARDIMCI: GEÇERLİ KEY BUL ---------------- #
def get_valid_key_index(start_index): # Geçerli API key indexini bul
    n = len(API_KEYS) # Toplam key sayısı
    if not n: 
        return None # Key yoksa None döndür
    idx = start_index % n # Başlangıç indexi
    for _ in range(n): # Tüm keyleri kontrol et
        key = API_KEYS[idx] # Mevcut key
        if key and key.strip(): # Key geçerliyse
            return idx # Geçerli indexi döndür
        idx = (idx + 1) % n # Sonraki index
    return None # Geçerli key bulunamadı

# ---------------- GEMINI ÖZETLEME ---------------- #
def parcalara_bol_ve_ozetle(full_text, stop_flag): 
    global current_key_index # Global key indexi
    if not full_text: 
        return "" # Boş metin için boş döndür

    parcalar = [full_text[i:i+MAX_PARCA_UZUNLUK] for i in range(0, len(full_text), MAX_PARCA_UZUNLUK)] # Metni parçalara böl
    ozetler = [] # Özetleri tutacak liste

    for idx, parca in enumerate(parcalar, 1): 
        if stop_flag(): 
            return "Durduruldu" # Durdurma kontrolü

        attempt = 0 # Deneme sayacı
        while attempt < MAX_RETRIES: 
            if stop_flag(): 
                return "Durduruldu" # Durdurma kontrolü

            valid_idx = get_valid_key_index(current_key_index) # Geçerli key indexi al
            if valid_idx is None: 
                return "Özet alınamadı" # Geçerli key yoksa hata döndür
            current_key_index = valid_idx # Geçerli indexi güncelle

            try: 
                genai.configure(api_key=API_KEYS[current_key_index]) # API keyi yapılandır
                local_model = genai.GenerativeModel("gemini-2.5-flash") # Gemini modeli oluştur
                prompt = f"Aşağıdaki metni özetle:\n{parca}\nSadece özeti döndür." # Özetleme promptu
                response = local_model.generate_content(prompt) # İçerik oluştur
                text = getattr(response, "text", "") or "" # Yanıt metnini al
                text = text.strip() # Metni temizle
                if not text: 
                    raise ValueError("Gemini özeti boş döndü") # Boş özet hatası
                ozetler.append(text) # Özet ekle
                time.sleep(REQUEST_DELAY) # İstekler arası bekleme
                break # Başarılı, döngüden çık
            except Exception as e:  
                err = str(e).lower() # Hata mesajı
                if "quota" in err: 
                    current_key_index = (current_key_index + 1) % len(API_KEYS) # Sonraki keye geç
                    log_key_change(f"API key değişti! Yeni key index: {current_key_index}") # Key değişim logu
                    time.sleep(2) # Bekleme
                    continue # Tekrar dene
                time.sleep(2) # Diğer hatalarda bekle
                attempt += 1 # Deneme sayısını artır
        else: 
            ozetler.append("Özet alınamadı") # Maksimum deneme aşıldıysa hata ek
 
    return " ".join(ozetler) # Tüm özetleri birleştir ve döndür

# ---------------- MODEL TABANLI KONTROLLER ---------------- #
def kontrol_baslik(veri, stop_flag): 
    if stop_flag(): 
        return None # Durdurma kontrolü
    try: 
        text = veri.get("full_answer", "") # full_answer al
        if not text: 
            return None # Boşsa None döndür
        ozet = parcalara_bol_ve_ozetle(text, stop_flag) # Özetle
        if stop_flag(): 
            return None # Durdurma kontrolü
        if "başlık" in ozet.lower():    
            return ["Başlık tespit edildi"] # Başlık tespit edildi
        return None # Başlık yok
    except Exception: 
        return None # Hata durumunda None döndür

def kontrol_atif(veri, stop_flag): 
    if stop_flag(): 
        return None # Durdurma kontrolü
    try: 
        text = veri.get("full_answer", "") # full_answer al
        if not text: 
            return None # Boşsa None döndür
        ozet = parcalara_bol_ve_ozetle(text, stop_flag) # Özetle
        if any(kelime in ozet.lower() for kelime in ["uyumsuz", "bağlam"]): 
            return [f"Atıf kontrolü: {ozet}"] # Atıf tespit edildi
        return None # Atıf yok
    except Exception: 
        return None #çıktıları kontrol et

# ---------------- VERİ İŞLEME ---------------- #
def veri_isle(veri, stop_flag):
    if stop_flag(): 
        return None # Durdurma kontrolü
    hatalar = [] # Hataları tutacak liste
    for f in [kontrol_id, kontrol_parantez, kontrol_uzunluk]: 
        r = f(veri) # Fonksiyonu çağır
        if r: 
            hatalar.extend(r if isinstance(r, list) else [r]) # Hataları ekle
    for f in [kontrol_baslik, kontrol_atif]: 
        r = f(veri, stop_flag) # Model tabanlı kontrol fonksiyonunu çağır
        if r: 
            hatalar.extend(r if isinstance(r, list) else [r]) # Hataları ekle
    return {"veri_id": veri.get("veri_id"), "hata_turleri": hatalar} if hatalar else None # Hata varsa döndür

# ---------------- Tkinter Arayüz (Dark Mode) ---------------- #
class App:
    def __init__(self, root):
        self.root = root # Ana pencere
        self.root.title("JSON Kontrol Aracı") # Pencere başlığı
        self.root.geometry("420x480") # P
        self.root.resizable(False, False) # P

        # --- DARK MODE TEMASI --- #
        bg_color = "#1e1e1e" 
        fg_color = "#ffffff"
        accent_color = "#3a86ff"
        btn_bg = "#2d2d2d"
        progress_color = "#4cc9f0"

        root.configure(bg=bg_color)
        style = ttk.Style()
        style.theme_use("clam")

        # --- Stil ayarları --- #
        style.configure("TFrame", background=bg_color)
        style.configure("TLabel", background=bg_color, foreground=fg_color, font=("Segoe UI", 10))
        style.configure("TButton",
                        font=("Segoe UI", 10),
                        padding=5,
                        relief="flat",
                        background=btn_bg,
                        foreground=fg_color)
        style.map("TButton",
                  background=[("active", accent_color)],
                  foreground=[("active", "#ffffff")])
        style.configure("TProgressbar",
                        thickness=20,
                        troughcolor="#333333",
                        background=progress_color)

        self.data = []
        self.hatalar = []
        self.temiz_veriler = []
        self.hatalar_lock = threading.Lock()
        self.stop_flag = False
        self.current_index = 0
        self.processing_thread = None

        # --- Ana çerçeve --- #
        frame = ttk.Frame(root, padding=15)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="JSON Kontrol Aracı", font=("Segoe UI", 12, "bold"), foreground="#00b4d8").pack(pady=(0, 10))

        # --- Butonlar --- #
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(pady=10)

        self.load_btn = ttk.Button(btn_frame, text="📂 Dosya Yükle", command=self.load_file, width=20)
        self.load_btn.grid(row=0, column=0, pady=5)

        self.start_btn = ttk.Button(btn_frame, text="▶ Başlat", command=self.start_processing, state='disabled', width=20)
        self.start_btn.grid(row=1, column=0, pady=5)

        self.stop_btn = ttk.Button(btn_frame, text="⏸ Durdur", command=self.stop_processing, width=20)
        self.stop_btn.grid(row=2, column=0, pady=5)

        self.resume_btn = ttk.Button(btn_frame, text="⏩ Devam Et", command=self.resume_processing, state='disabled', width=20)
        self.resume_btn.grid(row=3, column=0, pady=5)

        self.finish_btn = ttk.Button(btn_frame, text="🛑 Bitir", command=self.finish_processing, width=20)
        self.finish_btn.grid(row=4, column=0, pady=5)

        ttk.Separator(frame, orient='horizontal').pack(fill='x', pady=10)

        # --- Durum ve ilerleme --- #
        self.progress = ttk.Progressbar(frame, orient='horizontal', length=350, mode='determinate')
        self.progress.pack(pady=10)

        self.label = ttk.Label(frame, text="Hazır", foreground=fg_color)
        self.label.pack(pady=5)

        # --- Kaydet butonu --- #
        ttk.Separator(frame, orient='horizontal').pack(fill='x', pady=10)
        self.save_btn = ttk.Button(frame, text="💾 Kaydet", command=self.save_files, state='disabled', width=20)
        self.save_btn.pack(pady=10)

        # --- Arka planları doğrudan ayarla (bazı temalarda gerekir) --- #
        for widget in frame.winfo_children():
            if isinstance(widget, ttk.Frame):
                widget.configure(style="TFrame")
            elif isinstance(widget, ttk.Label):
                widget.configure(style="TLabel")
            elif isinstance(widget, ttk.Button):
                widget.configure(style="TButton")

    # ---------------- Buton Fonksiyonları ---------------- #
    def load_file(self):
        path = filedialog.askopenfilename(filetypes=[("JSON/CSV Files", "*.json *.csv")]) # Dosya seçme penceresi
        if not path: 
            return # Dosya seçilmediyse çık
        if path.endswith(".json"):
            with open(path, "r", encoding="utf-8") as f: 
                self.data = json.load(f) # JSON dosyasını yükle
        else:
            with open(path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f) # CSV dosyasını oku
                self.data = [row for row in reader] # Verileri listeye ekle
        self.label.config(text=f"{len(self.data)} veri yüklendi.") # Durum güncelle
        self.start_btn.config(state='normal') # Başlat butonunu etkinleştir

    def start_processing(self): # İşlem başlat
        self.stop_flag = False # Durdurma bayrağını sıfırla
        self.current_index = 0 # Başlangıç indexi
        self.hatalar.clear() # Hataları temizle
        self.temiz_veriler.clear() # Temiz verileri temizle
        self.start_btn.config(state='disabled') # Başlat butonunu devre dışı bırak
        self.resume_btn.config(state='disabled') # Devam et butonunu devre dışı bırak
        self.processing_thread = threading.Thread(target=self.process_data, daemon=True) # İşleme iş parçacığını oluştur
        self.processing_thread.start() # İşleme iş parçacığını başlat

    def stop_processing(self):
        self.stop_flag = True # Durdurma bayrağını ayarla
        self.label.config(text=f"İşlem durduruldu! ({self.current_index}. veride)") # Durum güncelle
        self.resume_btn.config(state='normal') # Devam et butonunu etkinleştir
        self.start_btn.config(state='normal') # Başlat butonunu etkinleştir

    def resume_processing(self):
        if self.stop_flag:
            self.stop_flag = False # Durdurma bayrağını sıfırla
            self.start_btn.config(state='disabled') # Başlat butonunu devre dışı bırak
            self.resume_btn.config(state='disabled') # Devam et butonunu devre dışı bırak
            self.processing_thread = threading.Thread(target=self.process_data, daemon=True) # İşleme iş parçacığını oluştur
            self.processing_thread.start() # İşleme iş parçacığını başlat
            self.label.config(text=f"{self.current_index}. veriden devam ediliyor...") # Durum güncelle

    def finish_processing(self):
        self.stop_flag = True # Durdurma bayrağını ayarla
        self.label.config(text="İşlem bitirildi. Kaydedebilirsiniz.") # Durum güncelle
        self.save_btn.config(state='normal') # Kaydet butonunu etkinleştir
        threading.Thread(target=lambda: mail_gonder(
            "Program Bitirildi",
            f"Kullanıcı işlemi bitirdi.\nİşlenen veri: {self.current_index}\nToplam hata: {len(self.hatalar)}"
        ), daemon=True).start() # E-posta gönder

    def process_data(self):
        total = len(self.data) # Toplam veri sayısı
        start = self.current_index # Başlangıç indexi

        for i in range(start, total):
            if self.stop_flag:
                self.current_index = i # Mevcut indexi güncelle
                break # Durdurma kontrolü

            start_time = time.time() # İşlem başlangıç zamanı
            v = self.data[i] # Mevcut veri
            r = veri_isle(v, lambda: self.stop_flag) # Veriyi işle
            elapsed = time.time() - start_time # İşlem süresi

            if r:
                with self.hatalar_lock: 
                    self.hatalar.append(r) # Hataları ekle
            else: 
                self.temiz_veriler.append(v) # Temiz verileri ekle

            log_terminal(f"{i+1}/{total} veri işlendi ({elapsed:.1f} saniye)") # Terminal logu

            self.current_index = i + 1 # Mevcut indexi güncelle
            self.progress['value'] = (self.current_index / total) * 100 # İlerleme çubuğunu güncelle
            self.label.config(text=f"{self.current_index}/{total} işlendi") # Durum güncelle

        if not self.stop_flag:
            self.label.config(text="Tüm veriler işlendi!") # Durum güncelle
            self.save_btn.config(state='normal') # Kaydet butonunu etkinleştir
            threading.Thread(target=lambda: mail_gonder(
                "Program Tamamlandı",
                f"Toplam veri: {total}\nHatalı: {len(self.hatalar)}" 
            ), daemon=True).start() # E-posta gönder

    def save_files(self):
        folder = filedialog.askdirectory(title="Kayıt klasörü seç") # Klasör seçme penceresi
        if not folder:
            folder = os.path.join(os.getcwd(), "kayitlar") # Varsayılan klasör
        os.makedirs(folder, exist_ok=True) # Klasör yoksa oluştur

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S") # Zaman damgası
        hatalar_path = os.path.join(folder, f"hatalar_{timestamp}.json") # Hatalar dosya yolu
        temiz_path = os.path.join(folder, f"temiz_veriler_{timestamp}.json") # Temiz veriler dosya yolu

        with open(hatalar_path, "w", encoding="utf-8") as f: 
            json.dump(self.hatalar, f, ensure_ascii=False, indent=4) # Hataları kaydet
        with open(temiz_path, "w", encoding="utf-8") as f:
            json.dump(self.temiz_veriler, f, ensure_ascii=False, indent=4) # Temiz verileri kaydet
        messagebox.showinfo("Kaydedildi", f"Veriler kaydedildi:\n{hatalar_path}") # Bilgi mesajı

# ---------------- UYGULAMA ---------------- #
if __name__ == "__main__": 
    sys.stdout = sys.__stdout__ # Standart çıktıyı geri yükle
    sys.stderr = sys.__stderr__ # Standart hatayı geri yükle

    root = tk.Tk() # Ana pencere oluştur
    app = App(root) # Uygulama sınıfını başlat
    root.mainloop() # Ana döngüyü başlat
