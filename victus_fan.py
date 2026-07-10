#!/usr/bin/env python3
import customtkinter as ctk
import tkinter as tk
import os
import glob
import shutil
import subprocess
import threading
import logging

# Loglama ayarı — hatalar hem konsola hem dosyaya yazılır
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(os.path.expanduser("~/.victus_fan.log"), mode="a"),
    ]
)
logger = logging.getLogger("VictusFan")

"""
VICTUS FAN KONTROL - EĞİTİM AMAÇLI MİMARİ AÇIKLAMASI
===================================================

Bu uygulama, daha okunaklı ve yönetilebilir olması için "Nesne Yönelimli Programlama (OOP)"
mantığıyla (yani Sınıflar / Class'lar kullanılarak) yazılmıştır.

Uygulama temel olarak iki "Uzman" parçaya ayrılmıştır:
1. HardwareManager (Donanım Yöneticisi): Arayüzün ne olduğu umrunda değildir.
   Sadece fan devri okumak, Linux dosyalarına (/sys/class/hwmon) erişmek,
   sisteme komut göndermek ve sistemi otomatik olarak tespit etmekle sorumludur.
   detect_system_capabilities() ile açılışta sistemi tarar:
     - GPU tipi (Nvidia, AMD, entegre)
     - Parlaklık aracı (brightnessctl, light veya desteksiz)
     - Güç profil yöneticisi (powerprofilesctl veya desteksiz)
     - Fan kontrol desteği (HP Victus pwm1_enable dosyası)

2. VictusApp (Arayüz Yöneticisi): Donanımın Linux'ta nerede olduğuyla ilgilenmez.
   HardwareManager'a "Bana sıcaklığı ver" der, ekrana çizer.
   Butona basıldığında HardwareManager'a "Fanı turboya al" der.
   Fan kontrolü desteklenmiyorsa ilgili butonları devre dışı bırakır.

Bu şekilde "Arayüz" ve "Arka Plan" kodları birbirine girmemiş olur. (Buna "Kapsülleme/Encapsulation" denir).
"""

# ==============================================================================
# 1. DONANIM YÖNETİCİSİ SINIFI (HardwareManager)
# ==============================================================================
class HardwareManager:
    """Sistemin donanım dosyalarını tarayan ve komutları çalıştıran sınıf."""
    
    def __init__(self):
        # __init__ metodu, sınıf ilk çağrıldığında otomatik çalışan başlatıcıdır.
        # "self" kelimesi, sınıfın kendine ait eşyalarını (değişkenlerini) taşıdığı çantadır.
        self.fan1_path = self._find_sensor_path('fan1_input')
        self.fan2_path = self._find_sensor_path('fan2_input')
        self.cpu_temp_path = self._find_sensor_path('temp1_input')
        self.pwm_path = self._find_pwm_path()

        # Sistem yeteneklerini otomatik olarak tespit et
        self.capabilities = self.detect_system_capabilities()

        # Bulunan yolları logla — hata ayıklarken çok işe yarar
        logger.info(f"Fan1 yolu: {self.fan1_path}")
        logger.info(f"Fan2 yolu: {self.fan2_path}")
        logger.info(f"CPU sıcaklık yolu: {self.cpu_temp_path}")
        logger.info(f"PWM yolu: {self.pwm_path}")
        logger.info(f"Sistem yetenekleri: {self.capabilities}")

    def _find_sensor_path(self, sensor_name):
        # Başında alt çizgi (_) olan fonksiyonlar, sınıfın sadece kendi içinde kullandığı gizli (private) yardımcı fonksiyonlardır.
        for path in glob.glob('/sys/class/hwmon/hwmon*/'):
            target = os.path.join(path, sensor_name)
            if os.path.exists(target):
                return target
        logger.warning(f"Sensör bulunamadı: {sensor_name}")
        return None

    def _find_pwm_path(self):
        for path in glob.glob('/sys/class/hwmon/hwmon*/name'):
            try:
                with open(path, 'r') as f:
                    if f.read().strip() == 'hp':
                        pwm_path = os.path.join(os.path.dirname(path), 'pwm1_enable')
                        if os.path.exists(pwm_path):
                            return pwm_path
                        else:
                            logger.warning(f"HP hwmon bulundu ama pwm1_enable yok: {os.path.dirname(path)}")
            except PermissionError:
                logger.warning(f"Yetki hatası, dosya okunamadı: {path}")
            except OSError as e:
                logger.error(f"Dosya okuma hatası ({path}): {e}")
        logger.warning("PWM kontrol dosyası bulunamadı!")
        return None

    def detect_system_capabilities(self):
        """
        Sistemdeki mevcut donanım ve yazılım araçlarını otomatik olarak tespit eder.
        Bu sayede uygulama farklı Linux dağıtımlarında ve farklı donanımlarda
        yüklü olan araçlara göre doğru komutu seçer.

        Döndürdüğü sözlük (dict) anahtarları:
          - 'fan_control'    : bool  — HP fan PWM kontrolü destekleniyor mu?
          - 'gpu_vendor'     : str   — 'nvidia', 'amd', 'intel' veya 'unknown'
          - 'backlight_cmd'  : str   — Parlaklık komutu adı ('brightnessctl', 'light') ya da None
          - 'power_manager'  : str   — Güç profil yöneticisi ('powerprofilesctl', 'tuned-adm') ya da None
          - 'nvidia_settings': bool  — nvidia-settings aracı mevcut mu?
        """
        caps = {
            'fan_control':     False,
            'gpu_vendor':      'unknown',
            'backlight_cmd':   None,
            'power_manager':   None,
            'nvidia_settings': False,
        }

        # --- 1. Fan PWM kontrolü ---
        # HP Victus'a özgü pwm1_enable dosyası bulunduysa fan kontrolü aktiftir.
        caps['fan_control'] = (self.pwm_path is not None)

        # --- 2. GPU tespiti ---
        # /sys/class/hwmon altındaki hwmon 'name' dosyalarını tara.
        for name_path in glob.glob('/sys/class/hwmon/hwmon*/name'):
            try:
                with open(name_path, 'r') as f:
                    name = f.read().strip().lower()
                if name in ('amdgpu', 'radeon'):
                    caps['gpu_vendor'] = 'amd'
                    break
                elif name == 'nvidia':
                    caps['gpu_vendor'] = 'nvidia'
                    break
                elif name in ('i915', 'xe', 'intel'):
                    caps['gpu_vendor'] = 'intel'
                    # Intel bulunsa bile devam et — daha iyi eşleşme olabilir
            except OSError:
                pass
        # /proc/driver/nvidia varlığını da kontrol et (nvidia modülü yüklüyse)
        if caps['gpu_vendor'] == 'unknown' and os.path.isdir('/proc/driver/nvidia'):
            caps['gpu_vendor'] = 'nvidia'

        # --- 3. nvidia-settings aracı ---
        caps['nvidia_settings'] = shutil.which('nvidia-settings') is not None

        # --- 4. Parlaklık (backlight) aracı ---
        # Önce brightnessctl, sonra light, yoksa None.
        for tool in ('brightnessctl', 'light', 'xbacklight'):
            if shutil.which(tool) is not None:
                caps['backlight_cmd'] = tool
                break

        # --- 5. Güç profil yöneticisi ---
        # powerprofilesctl (GNOME/Fedora) veya tuned-adm (RHEL/CentOS/openSUSE)
        for tool in ('powerprofilesctl', 'tuned-adm'):
            if shutil.which(tool) is not None:
                caps['power_manager'] = tool
                break

        logger.info(
            f"[Tespit] fan_control={caps['fan_control']} | "
            f"GPU={caps['gpu_vendor']} | "
            f"backlight={caps['backlight_cmd']} | "
            f"power_manager={caps['power_manager']} | "
            f"nvidia-settings={caps['nvidia_settings']}"
        )
        return caps

    def _read_file_safe(self, filepath):
        """Bir dosyayı güvenli şekilde okur, hata olursa None döndürür."""
        if not filepath:
            return None
        try:
            with open(filepath, 'r') as f:
                return f.read().strip()
        except PermissionError:
            logger.warning(f"Yetki hatası, okunamadı: {filepath}")
        except FileNotFoundError:
            logger.error(f"Dosya kayboldu: {filepath}")
        except OSError as e:
            logger.error(f"Dosya okuma hatası ({filepath}): {e}")
        return None

    def get_gpu_temp(self):
        """Ekran kartı sıcaklığını bulup döndürür."""
        for path in glob.glob('/sys/class/hwmon/hwmon*/name'):
            try:
                with open(path, 'r') as f:
                    name = f.read().strip()
                if name in ['amdgpu', 'nvidia']:
                    t = os.path.join(os.path.dirname(path), 'temp1_input')
                    raw = self._read_file_safe(t)
                    if raw is not None:
                        return int(raw) // 1000
            except (ValueError, TypeError) as e:
                logger.error(f"GPU sıcaklık dönüştürme hatası: {e}")
            except OSError as e:
                logger.error(f"GPU sensör okuma hatası: {e}")
        return None

    def read_sensors(self):
        """Tüm sensörleri okutup Python sözlüğü (Dictionary) olarak geri yollar."""
        data = {"fan1": None, "fan2": None, "cpu": None, "gpu": self.get_gpu_temp()}
        
        raw_fan1 = self._read_file_safe(self.fan1_path)
        if raw_fan1 is not None:
            try:
                data["fan1"] = int(raw_fan1)
            except ValueError:
                logger.error(f"Fan1 değeri sayıya çevrilemedi: '{raw_fan1}'")

        raw_fan2 = self._read_file_safe(self.fan2_path)
        if raw_fan2 is not None:
            try:
                data["fan2"] = int(raw_fan2)
            except ValueError:
                logger.error(f"Fan2 değeri sayıya çevrilemedi: '{raw_fan2}'")

        raw_cpu = self._read_file_safe(self.cpu_temp_path)
        if raw_cpu is not None:
            try:
                data["cpu"] = int(raw_cpu) // 1000
            except ValueError:
                logger.error(f"CPU sıcaklık değeri sayıya çevrilemedi: '{raw_cpu}'")

        return data

    def set_fan_mode(self, mode):
        """
        Fan modunu değiştirir. mode=0 -> Turbo (full speed), mode=2 -> Otomatik (BIOS kontrol)
        
        Güvenlik Stratejisi:
          1. Önce doğrudan dosyaya yazmayı dene (udev kuralları kuruluysa şifresiz çalışır).
          2. PermissionError alınırsa → sadece o dosya için 'pkexec tee' ile yaz.
             Bu sayede tüm GUI'yi root olarak çalıştırmak yerine yalnızca
             bu tek yazma işlemi için yetki yükseltmesi yapılır.
        """
        if not self.pwm_path:
            return "HATA: Fan kontrol dosyası (pwm1_enable) bulunamadı."
        
        # Güvenlik: mode değeri sadece bilinen değerler olabilir
        allowed_modes = {0, 2}
        if mode not in allowed_modes:
            logger.error(f"Geçersiz fan modu: {mode} (izin verilen: {allowed_modes})")
            return f"HATA: Geçersiz fan modu: {mode}"

        try:
            # 1. Adım: Doğrudan yazma (udev kuralları kuruluysa başarılı olur)
            with open(self.pwm_path, 'w') as f: 
                f.write(str(mode))
            logger.info(f"Fan modu değiştirildi: {mode} (0=Turbo, 2=Otomatik)")
            return "BAŞARILI"
        except PermissionError:
            logger.info("Doğrudan yazma başarısız — pkexec tee ile yetki yükseltmesi deneniyor...")
            # 2. Adım: Sadece bu dosya yazımı için pkexec tee kullan (shell=False, güvenli)
            try:
                result = subprocess.run(
                    ["pkexec", "tee", self.pwm_path],
                    input=str(mode),
                    capture_output=True, text=True, timeout=30
                )
                if result.returncode == 0:
                    logger.info(f"Fan modu pkexec ile değiştirildi: {mode}")
                    return "BAŞARILI"
                elif result.returncode == 126:
                    # Kullanıcı pkexec şifre penceresini iptal etti
                    logger.warning("Kullanıcı yetki isteğini iptal etti.")
                    return "İPTAL: Yetki isteği reddedildi."
                else:
                    logger.error(f"pkexec tee başarısız (kod={result.returncode}): {result.stderr.strip()}")
                    return f"HATA: Yetki yükseltme başarısız oldu."
            except FileNotFoundError:
                logger.error("pkexec bulunamadı — polkit kurulu değil.")
                return "YETKİ YOK: Lütfen 'sudo ./install.sh' ile udev kurallarını kurun."
            except subprocess.TimeoutExpired:
                logger.error("pkexec zaman aşımına uğradı.")
                return "HATA: Yetki isteği zaman aşımına uğradı."
        except OSError as e:
            logger.error(f"Fan modu değiştirme hatası: {e}")
            return f"HATA: {str(e)}"

    def get_current_fan_mode(self):
        """Mevcut fan modunu okur. 0=Turbo, 2=Otomatik, None=bilinmiyor."""
        raw = self._read_file_safe(self.pwm_path)
        if raw is not None:
            try:
                return int(raw)
            except ValueError:
                logger.error(f"Fan modu değeri sayıya çevrilemedi: '{raw}'")
        return None

    def _run_command_safe(self, cmd_list):
        """
        Bir komutu arka planda (thread ile) GÜVENLİ şekilde çalıştırır.
        
        GÜVENLİK: shell=False kullanılır — komut doğrudan çalıştırılır,
        shell yorumlayıcısından geçmez. Bu sayede shell injection saldırıları önlenir.
        cmd_list mutlaka bir Python listesi olmalıdır: ["komut", "arg1", "arg2"]
        """
        if not isinstance(cmd_list, list):
            logger.error(f"GÜVENLİK: _run_command_safe'e string verildi, liste bekleniyor: {cmd_list}")
            return
        
        def _run():
            try:
                result = subprocess.run(cmd_list, capture_output=True, text=True, timeout=10)
                if result.returncode != 0 and result.stderr.strip():
                    logger.warning(f"Komut uyarısı ({cmd_list}): {result.stderr.strip()}")
            except FileNotFoundError:
                logger.warning(f"Komut bulunamadı: {cmd_list[0]}")
            except subprocess.TimeoutExpired:
                logger.error(f"Komut zaman aşımına uğradı: {cmd_list}")
            except Exception as e:
                logger.error(f"Komut çalıştırılamadı ({cmd_list}): {e}")
        
        thread = threading.Thread(target=_run, daemon=True)
        thread.start()

    # sysfs yazma için izin verilen değerler (whitelist)
    # Bu listedeki değerler dışında hiçbir şey donanım dosyalarına yazılamaz.
    _ALLOWED_SYSFS_VALUES = {
        'auto', 'high', 'low', 'manual',
        'profile_standard', 'profile_min_sclk', 'profile_peak',
        'battery', 'balanced', 'performance',
    }
    # PWM sayısal değerleri: 0-255 aralığında kabul edilir (aşağıda ayrıca kontrol edilir)

    def _write_sysfs_safe(self, filepath, value):
        """
        Bir sysfs dosyasına güvenli şekilde değer yazar.
        
        GÜVENLİK:
          - Path traversal koruması: Dosya yolunun /sys/ altında olduğu doğrulanır.
          - Değer doğrulama (whitelist): Yalnızca bilinen değerler kabul edilir.
          - Yetki hatası olursa sessizce loglar (udev kuralları kurulu değilse normal).
        """
        # --- Path traversal koruması ---
        # os.path.realpath() sembolik bağlantıları çözer ve "../" hilelerini engeller.
        real_path = os.path.realpath(filepath)
        if not real_path.startswith('/sys/'):
            logger.error(f"GÜVENLİK: sysfs dışı yola yazma engellendi: {filepath} → {real_path}")
            return
        
        # --- Değer doğrulama (whitelist) ---
        value_str = str(value).strip()
        is_allowed_string = value_str in self._ALLOWED_SYSFS_VALUES
        is_allowed_number = value_str.isdigit() and 0 <= int(value_str) <= 255
        
        if not (is_allowed_string or is_allowed_number):
            logger.error(
                f"GÜVENLİK: Geçersiz sysfs değeri engellendi: '{value_str}' "
                f"(izin verilen: {self._ALLOWED_SYSFS_VALUES} veya 0-255 arası sayı)"
            )
            return
        
        try:
            with open(real_path, 'w') as f:
                f.write(value_str)
            logger.info(f"sysfs yazıldı: {real_path} = {value_str}")
        except PermissionError:
            logger.warning(f"sysfs yazma yetki hatası (udev kuralları kurulu değil olabilir): {real_path}")
        except OSError as e:
            logger.error(f"sysfs yazma hatası ({real_path}): {e}")

    def activate_performance_mode(self):
        """
        Oyun / Yüksek Güç modunu etkinleştirir.
        Tespit edilen araçlara göre doğru komutu dinamik olarak seçer.
        GÜVENLİK: Tüm komutlar liste formatında, shell=False ile çalışır.
        """
        caps = self.capabilities

        # GPU hız profilini maksimuma çek
        if caps['nvidia_settings'] and caps['gpu_vendor'] == 'nvidia':
            self._run_command_safe(["nvidia-settings", "-a", "[gpu:0]/GPUPowerMizerMode=1"])
            logger.info("[Performans] Nvidia GPU: yüksek performans modu.")
        elif caps['gpu_vendor'] == 'amd':
            # AMD GPU için DPM performans seviyesi ayarla
            # GÜVENLİK: Shell for-loop yerine Python glob ile güvenli sysfs yazma
            for dpm_path in glob.glob('/sys/class/drm/card*/device/power_dpm_force_performance_level'):
                self._write_sysfs_safe(dpm_path, 'high')
            logger.info("[Performans] AMD GPU: yüksek performans seviyesi.")
        else:
            logger.info("[Performans] Desteklenen GPU bulunamadı, GPU komutu atlandı.")

        # Parlaklığı %100'e çek
        backlight = caps['backlight_cmd']
        if backlight == 'brightnessctl':
            self._run_command_safe(["brightnessctl", "s", "100%"])
        elif backlight == 'light':
            self._run_command_safe(["light", "-S", "100"])
        elif backlight == 'xbacklight':
            self._run_command_safe(["xbacklight", "-set", "100"])
        else:
            logger.info("[Performans] Parlaklık aracı bulunamadı, atlandı.")

        # Güç profilini yüksek performansa ayarla
        pm = caps['power_manager']
        if pm == 'powerprofilesctl':
            self._run_command_safe(["powerprofilesctl", "set", "performance"])
        elif pm == 'tuned-adm':
            self._run_command_safe(["tuned-adm", "profile", "throughput-performance"])
        else:
            logger.info("[Performans] Güç profil yöneticisi bulunamadı, atlandı.")

        logger.info("Performans modu aktif edildi.")

    def activate_daily_mode(self):
        """
        Günlük / Güç Tasarrufu modunu etkinleştirir.
        Tespit edilen araçlara göre doğru komutu dinamik olarak seçer.
        GÜVENLİK: Tüm komutlar liste formatında, shell=False ile çalışır.
        """
        caps = self.capabilities

        # GPU'yu güç tasarrufu moduna al
        if caps['nvidia_settings'] and caps['gpu_vendor'] == 'nvidia':
            self._run_command_safe(["nvidia-settings", "-a", "[gpu:0]/GPUPowerMizerMode=0"])
            logger.info("[Günlük] Nvidia GPU: güç tasarrufu modu.")
        elif caps['gpu_vendor'] == 'amd':
            # GÜVENLİK: Shell for-loop yerine Python glob ile güvenli sysfs yazma
            for dpm_path in glob.glob('/sys/class/drm/card*/device/power_dpm_force_performance_level'):
                self._write_sysfs_safe(dpm_path, 'auto')
            logger.info("[Günlük] AMD GPU: otomatik güç yönetimi.")
        else:
            logger.info("[Günlük] Desteklenen GPU bulunamadı, GPU komutu atlandı.")

        # Parlaklığı %50'ye düşür
        backlight = caps['backlight_cmd']
        if backlight == 'brightnessctl':
            self._run_command_safe(["brightnessctl", "s", "50%"])
        elif backlight == 'light':
            self._run_command_safe(["light", "-S", "50"])
        elif backlight == 'xbacklight':
            self._run_command_safe(["xbacklight", "-set", "50"])
        else:
            logger.info("[Günlük] Parlaklık aracı bulunamadı, atlandı.")

        # Güç profilini dengeli moda al
        pm = caps['power_manager']
        if pm == 'powerprofilesctl':
            self._run_command_safe(["powerprofilesctl", "set", "balanced"])
        elif pm == 'tuned-adm':
            self._run_command_safe(["tuned-adm", "profile", "balanced"])
        else:
            logger.info("[Günlük] Güç profil yöneticisi bulunamadı, atlandı.")

        logger.info("Günlük mod aktif edildi.")

    def kill_games(self):
        """
        Oyun süreçlerini güvenli şekilde kapatır.
        GÜVENLİK: shell=False — her hedef ayrı liste elemanı olarak verilir,
        shell injection mümkün değildir. Normal kullanıcı olarak çalıştığı için
        sadece kendi kullanıcısına ait işlemleri öldürebilir.
        """
        targets = ["steam", "ForzaHorizon4.exe", "cs2"]
        for target in targets:
            # GÜVENLİK: "--" ile argüman enjeksiyonu önlenir.
            # Hedef adı "-" ile başlarsa killall onu bayrak olarak yorumlayamaz.
            self._run_command_safe(["killall", "-9", "--", target])
        logger.info("Oyun kapatma komutları gönderildi.")


# ==============================================================================
# 2. ARAYÜZ YÖNETİCİSİ SINIFI (VictusApp)
# ==============================================================================
class VictusApp(ctk.CTk):  # CTk sınıfının tüm güçlerini (pencere oluşturma özelliklerini) miras (inherit) aldık.
    """Uygulamanın grafiksel arayüzünü (GUI) yöneten ana sınıf."""
    
    # Akıllı Otomatik Fan Modu Eşikleri
    # Sıcaklık bu değerleri aşarsa fan otomatik olarak turbo'ya geçer
    TEMP_TURBO_THRESHOLD = 80   # °C — bu sıcaklığın üstünde turbo devreye girer
    TEMP_SAFE_THRESHOLD = 65    # °C — bu sıcaklığın altına düşünce otomatik moda geri döner
    AUTO_CHECK_INTERVAL = 800   # ms — sıcaklık kontrol sıklığı (0.8 saniye)
    
    def __init__(self):
        # 1. Aşama: Orijinal CTk penceresini ayağa kaldırmak için super() kullanırız.
        super().__init__()
        
        # 1.1 Aşama: Pencere ikonunu ayarla
        try:
            icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "victus_icon.png")
            if os.path.exists(icon_path):
                self.iconphoto(False, tk.PhotoImage(file=icon_path))
        except Exception:
            pass
        
        # 2. Aşama: Donanım yöneticimizi "işe alıyoruz" (sınıf içinde bir değişkene atıyoruz)
        self.hw = HardwareManager()
        
        # 3. Aşama: Akıllı otomatik mod durumu
        self.smart_auto_enabled = False   # Akıllı otomatik mod açık mı?
        self._turbo_active = False        # Şu an turbo'ya zorlanmış mı?
        self._turbo_hold_count = 0        # Turbo'da kaç döngü kaldı (ani geçişleri önler)
        
        # 4. Aşama: Pencere Ayarlarımız (CustomTkinter özellikleri)
        self.title("Victus Command Center")
        self.geometry("520x720")
        self.resizable(False, False)
        
        # CTK ile temanın Dark moda kilitlenmesi veya sisteme (System) uyması sağlanabilir.
        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("blue")

        # 5. Aşama: Ekrana objeleri yerleştirmeye (çizmeye) başlıyoruz.
        self._build_ui()

        # 5.1 Aşama: Fan kontrolü uyumluluğunu kontrol et, gerekirse butonları kilitle
        self._apply_fan_compat_ui()
        
        # 6. Aşama: Sensör veri okuma döngüsünü başlatıyoruz.
        self._update_loop()

    def _build_ui(self):
        """Arayüz elemanlarını ekran üzerine paketleyen (pack) fonksiyon."""
        
        # --- ANA BAŞLIK ÇERÇEVESİ ---
        self.top_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.top_frame.pack(fill="x", padx=20, pady=20)
        
        self.title_label = ctk.CTkLabel(self.top_frame, text="Victus Command Center", font=ctk.CTkFont(size=22, weight="bold"))
        self.title_label.pack(side="left")
        
        self.theme_btn = ctk.CTkButton(self.top_frame, text="Temayı Değiştir", width=120, command=self._toggle_theme)
        self.theme_btn.pack(side="right")

        # --- SENSÖR KARTI (Card) ---
        self.sensor_card = ctk.CTkFrame(self, corner_radius=15)
        self.sensor_card.pack(fill="x", padx=20, pady=10)
        
        self.sensor_head = ctk.CTkLabel(self.sensor_card, text="SİSTEM DURUMU", font=ctk.CTkFont(size=12, weight="bold"), text_color="gray")
        self.sensor_head.pack(anchor="w", padx=20, pady=(15, 0))
        
        # Sıcaklık Yazıları
        self.temp_frame = ctk.CTkFrame(self.sensor_card, fg_color="transparent")
        self.temp_frame.pack(fill="x", padx=20, pady=10)
        
        self.lbl_cpu = ctk.CTkLabel(self.temp_frame, text="CPU: --°C", font=ctk.CTkFont(size=24, weight="bold"), text_color="#ff4757")
        self.lbl_cpu.pack(side="left", expand=True)
        
        self.lbl_gpu = ctk.CTkLabel(self.temp_frame, text="GPU: --°C", font=ctk.CTkFont(size=24, weight="bold"), text_color="#1e90ff")
        self.lbl_gpu.pack(side="left", expand=True)
        
        # Fan Devri Yazıları
        self.fan_frame = ctk.CTkFrame(self.sensor_card, fg_color="transparent")
        self.fan_frame.pack(fill="x", padx=20, pady=(10, 0))
        
        self.lbl_fan1 = ctk.CTkLabel(self.fan_frame, text="Fan 1: -- RPM", font=ctk.CTkFont(size=14))
        self.lbl_fan1.pack(side="left", expand=True)
        
        self.lbl_fan2 = ctk.CTkLabel(self.fan_frame, text="Fan 2: -- RPM", font=ctk.CTkFont(size=14))
        self.lbl_fan2.pack(side="left", expand=True)
        
        # Fan Modu Göstergesi
        self.fan_mode_frame = ctk.CTkFrame(self.sensor_card, fg_color="transparent")
        self.fan_mode_frame.pack(fill="x", padx=20, pady=(5, 0))
        
        self.lbl_fan_mode = ctk.CTkLabel(self.fan_mode_frame, text="Fan Modu: --", font=ctk.CTkFont(size=12), text_color="gray")
        self.lbl_fan_mode.pack()
        
        # Fan Kontrol Tuşları
        self.fan_ctrl_frame = ctk.CTkFrame(self.sensor_card, fg_color="transparent")
        self.fan_ctrl_frame.pack(fill="x", padx=20, pady=15)
        
        self.btn_auto = ctk.CTkButton(self.fan_ctrl_frame, text="OTOMATİK FAN", fg_color="#2980b9", hover_color="#1f618d", text_color="white",
                                      command=lambda: self._cmd_set_fan(2))
        self.btn_auto.pack(side="left", padx=5, expand=True, fill="x")
        
        self.btn_turbo = ctk.CTkButton(self.fan_ctrl_frame, text="TURBO FAN", fg_color="#d35400", hover_color="#a04000", text_color="white",
                                       command=lambda: self._cmd_set_fan(0))
        self.btn_turbo.pack(side="left", padx=5, expand=True, fill="x")

        # Sistem Bilgi Etiketi — tespit edilen donanım/araçları özet gösterir
        caps = self.hw.capabilities
        gpu_str = caps['gpu_vendor'].upper()
        bl_str  = caps['backlight_cmd'] or "Yok"
        pm_str  = caps['power_manager']  or "Yok"
        self.lbl_sysinfo = ctk.CTkLabel(
            self.sensor_card,
            text=f"GPU: {gpu_str}  |  Parlaklık: {bl_str}  |  Güç Profili: {pm_str}",
            font=ctk.CTkFont(size=10),
            text_color="gray"
        )
        self.lbl_sysinfo.pack(pady=(0, 12))

        # --- AKILLI OTOMATİK MOD KARTI ---
        self.smart_card = ctk.CTkFrame(self, corner_radius=15)
        self.smart_card.pack(fill="x", padx=20, pady=10)
        
        self.smart_head = ctk.CTkLabel(self.smart_card, text="AKILLI OTOMATİK FAN", font=ctk.CTkFont(size=12, weight="bold"), text_color="gray")
        self.smart_head.pack(anchor="w", padx=20, pady=(15, 5))
        
        self.smart_desc = ctk.CTkLabel(
            self.smart_card, 
            text=f"CPU/GPU {self.TEMP_TURBO_THRESHOLD}°C üstüne çıkınca turbo,\n{self.TEMP_SAFE_THRESHOLD}°C altına düşünce otomatiğe döner.",
            font=ctk.CTkFont(size=11), text_color="gray", justify="left"
        )
        self.smart_desc.pack(anchor="w", padx=20, pady=(0, 5))
        
        self.smart_toggle_frame = ctk.CTkFrame(self.smart_card, fg_color="transparent")
        self.smart_toggle_frame.pack(fill="x", padx=20, pady=(0, 15))
        
        self.btn_smart_auto = ctk.CTkButton(
            self.smart_toggle_frame, text="AKILLI MODU AÇ", 
            fg_color="#8e44ad", hover_color="#6c3483", text_color="white",
            command=self._toggle_smart_auto
        )
        self.btn_smart_auto.pack(side="left", padx=5, expand=True, fill="x")
        
        self.lbl_smart_status = ctk.CTkLabel(
            self.smart_toggle_frame, text="● KAPALI", 
            font=ctk.CTkFont(size=13, weight="bold"), text_color="#e74c3c"
        )
        self.lbl_smart_status.pack(side="left", padx=10)

        # --- PERFORMANS MODLARI KARTI ---
        self.perf_card = ctk.CTkFrame(self, corner_radius=15)
        self.perf_card.pack(fill="x", padx=20, pady=10)
        
        self.perf_head = ctk.CTkLabel(self.perf_card, text="PERFORMANS MODLARI", font=ctk.CTkFont(size=12, weight="bold"), text_color="gray")
        self.perf_head.pack(anchor="w", padx=20, pady=(15, 10))
        
        self.btn_game = ctk.CTkButton(self.perf_card, text="OYUN MODU (Full Güç)", fg_color="#e74c3c", hover_color="#c0392b", text_color="white",
                                      command=self._cmd_perf_mode)
        self.btn_game.pack(fill="x", padx=20, pady=5)
        
        self.btn_daily = ctk.CTkButton(self.perf_card, text="GÜNLÜK MOD (Tasarruf)", fg_color="#2ecc71", hover_color="#27ae60", text_color="white",
                                       command=self._cmd_daily_mode)
        self.btn_daily.pack(fill="x", padx=20, pady=5)
        
        self.btn_kill = ctk.CTkButton(self.perf_card, text="Tüm Oyunları Kapat", fg_color="#34495e", hover_color="#2c3e50", text_color="white",
                                      command=self._cmd_kill_games)
        self.btn_kill.pack(fill="x", padx=20, pady=(20, 20))
        
        # --- DURUM (STATUS) ÇUBUĞU ---
        self.status_lbl = ctk.CTkLabel(self, text="Sistem Hazır.", text_color="gray")
        self.status_lbl.pack(side="bottom", pady=15)

    # --------------------------------------------------------------------------
    # BUTON AKSİYONLARI VE ZAMAN DÖNGÜSÜ (EVENTS)
    # --------------------------------------------------------------------------

    def _apply_fan_compat_ui(self):
        """
        Fan kontrol uyumluluğuna göre arayüzü ayarlar.
        HP Victus pwm1_enable dosyası bulunamazsa fan ve akıllı mod butonlarını
        devre dışı bırakır ve kullanıcıya açıklayıcı bir mesaj gösterir.
        """
        if not self.hw.capabilities['fan_control']:
            # Fan kontrolü desteklenmiyor — butonları kilitle
            self.btn_auto.configure(
                state="disabled",
                text="OTOMATİK FAN (Desteklenmiyor)",
                fg_color="#555",
                hover_color="#555"
            )
            self.btn_turbo.configure(
                state="disabled",
                text="TURBO FAN (Desteklenmiyor)",
                fg_color="#555",
                hover_color="#555"
            )
            self.btn_smart_auto.configure(
                state="disabled",
                text="AKILLI MOD (Desteklenmiyor)",
                fg_color="#555",
                hover_color="#555"
            )
            self.lbl_fan_mode.configure(
                text="Fan Kontrolü: Bu sistemde desteklenmiyor ⚠️",
                text_color="#e67e22"
            )
            self.lbl_smart_status.configure(text="● N/A", text_color="gray")
            self.status_lbl.configure(
                text="⚠️ HP Victus fan kontrolü bu sistemde algılanamadı.",
                text_color="#e67e22"
            )
            logger.warning("Fan kontrol uyumluluğu yok — butonlar devre dışı bırakıldı.")
        else:
            self.status_lbl.configure(text="✅ Sistem Hazır — Fan kontrolü aktif.", text_color="#2ecc71")

    def _update_loop(self):
        """Sensör verilerini hızlıca güncelleyen döngü (her 0.8 saniye)."""
        try:
            # HardwareManager'dan güncel verileri (dictionary olarak) iste.
            data = self.hw.read_sensors()
            
            # Ekrana ilgili verileri bas — None kontrolü yap
            cpu_text = f"CPU: {data['cpu']}°C" if data['cpu'] is not None else "CPU: --°C"
            gpu_text = f"GPU: {data['gpu']}°C" if data['gpu'] is not None else "GPU: --°C"
            fan1_text = f"Fan 1: {data['fan1']} RPM" if data['fan1'] is not None else "Fan 1: -- RPM"
            fan2_text = f"Fan 2: {data['fan2']} RPM" if data['fan2'] is not None else "Fan 2: -- RPM"
            
            self.lbl_cpu.configure(text=cpu_text)
            self.lbl_gpu.configure(text=gpu_text)
            self.lbl_fan1.configure(text=fan1_text)
            self.lbl_fan2.configure(text=fan2_text)
            
            # Sıcaklık rengini dinamik yap
            if data['cpu'] is not None:
                if data['cpu'] >= 85:
                    self.lbl_cpu.configure(text_color="#ff0000")  # Kırmızı — kritik
                elif data['cpu'] >= 70:
                    self.lbl_cpu.configure(text_color="#ff4757")  # Turuncu-kırmızı
                else:
                    self.lbl_cpu.configure(text_color="#2ecc71")  # Yeşil — güvenli
            
            if data['gpu'] is not None:
                if data['gpu'] >= 85:
                    self.lbl_gpu.configure(text_color="#ff0000")
                elif data['gpu'] >= 70:
                    self.lbl_gpu.configure(text_color="#1e90ff")
                else:
                    self.lbl_gpu.configure(text_color="#2ecc71")
            
            # Fan modu göstergesini güncelle
            fan_mode = self.hw.get_current_fan_mode()
            if fan_mode == 0:
                self.lbl_fan_mode.configure(text="Fan Modu: TURBO 🔥", text_color="#e67e22")
            elif fan_mode == 2:
                self.lbl_fan_mode.configure(text="Fan Modu: OTOMATİK ✅", text_color="#3498db")
            else:
                self.lbl_fan_mode.configure(text=f"Fan Modu: {fan_mode if fan_mode is not None else '--'}", text_color="gray")
            
            # Akıllı otomatik mod — sıcaklığa göre fan modunu değiştir
            if self.smart_auto_enabled:
                self._smart_auto_check(data)
                
        except Exception as e:
            logger.error(f"Güncelleme döngüsü hatası: {e}")
        
        # Daha hızlı yoklama aralığı (0.8 saniye) — otomatik mod gecikmesini önler
        self.after(self.AUTO_CHECK_INTERVAL, self._update_loop)
    
    def _smart_auto_check(self, data):
        """Akıllı otomatik fan kontrolü — sıcaklık eşiklerine göre hızlı tepki verir."""
        cpu_temp = data.get('cpu')
        gpu_temp = data.get('gpu')
        
        # En yüksek sıcaklığı al (CPU veya GPU)
        temps = []
        if isinstance(cpu_temp, (int, float)):
            temps.append(cpu_temp)
        if isinstance(gpu_temp, (int, float)):
            temps.append(gpu_temp)
        
        if not temps:
            return  # Sensör verisi yoksa bir şey yapma
        
        max_temp = max(temps)
        
        if max_temp >= self.TEMP_TURBO_THRESHOLD:
            # Sıcaklık eşiği aşıldı — turbo'ya geç
            if not self._turbo_active:
                logger.info(f"🔥 Akıllı Mod: Sıcaklık {max_temp}°C — TURBO devreye alınıyor!")
                result = self.hw.set_fan_mode(0)
                if result == "BAŞARILI":
                    self._turbo_active = True
                    self._turbo_hold_count = 0
                    self.status_lbl.configure(
                        text=f"⚡ Akıllı Mod: {max_temp}°C — Turbo devrede!", 
                        text_color="#e67e22"
                    )
                else:
                    self.status_lbl.configure(text=f"Akıllı Mod Hatası: {result}", text_color="#e74c3c")
            self._turbo_hold_count = 0  # Sıcaklık hâlâ yüksekse sayacı sıfırla
            
        elif max_temp <= self.TEMP_SAFE_THRESHOLD and self._turbo_active:
            # Sıcaklık güvenli bölgeye düştü — ama hemen geçme, birkaç döngü bekle
            # (Hysteresis: ani sıcaklık geçişlerini önler)
            self._turbo_hold_count += 1
            HOLD_CYCLES = 5  # 5 döngü * 0.8s = 4 saniye bekleme süresi
            
            if self._turbo_hold_count >= HOLD_CYCLES:
                logger.info(f"✅ Akıllı Mod: Sıcaklık {max_temp}°C — Otomatik moda dönülüyor.")
                result = self.hw.set_fan_mode(2)
                if result == "BAŞARILI":
                    self._turbo_active = False
                    self._turbo_hold_count = 0
                    self.status_lbl.configure(
                        text=f"✅ Akıllı Mod: {max_temp}°C — Otomatik moda dönüldü.", 
                        text_color="#3498db"
                    )
                else:
                    self.status_lbl.configure(text=f"Akıllı Mod Hatası: {result}", text_color="#e74c3c")
        
    def _toggle_smart_auto(self):
        """Akıllı otomatik modu açar/kapatır."""
        self.smart_auto_enabled = not self.smart_auto_enabled
        
        if self.smart_auto_enabled:
            self.btn_smart_auto.configure(text="AKILLI MODU KAPAT", fg_color="#27ae60", hover_color="#1e8449")
            self.lbl_smart_status.configure(text="● AÇIK", text_color="#2ecc71")
            self.status_lbl.configure(text="Akıllı Otomatik Fan aktif — sıcaklık izleniyor.", text_color="#8e44ad")
            logger.info("Akıllı otomatik mod açıldı.")
        else:
            self.btn_smart_auto.configure(text="AKILLI MODU AÇ", fg_color="#8e44ad", hover_color="#6c3483")
            self.lbl_smart_status.configure(text="● KAPALI", text_color="#e74c3c")
            self._turbo_active = False
            self._turbo_hold_count = 0
            self.status_lbl.configure(text="Akıllı Otomatik Fan kapatıldı.", text_color="gray")
            logger.info("Akıllı otomatik mod kapatıldı.")
        
    def _cmd_set_fan(self, mode):
        # Akıllı modu devre dışı bırak — Manuel müdahale akıllı modu geçersiz kılmalı
        if self.smart_auto_enabled:
            self.smart_auto_enabled = False
            self._turbo_active = False
            self._turbo_hold_count = 0
            self.btn_smart_auto.configure(text="AKILLI MODU AÇ", fg_color="#8e44ad", hover_color="#6c3483")
            self.lbl_smart_status.configure(text="● KAPALI", text_color="#e74c3c")
            logger.info("Manuel fan kontrolü — Akıllı mod otomatik kapatıldı.")
        
        # Seçilen fan modunu Hardware Manager'a ilet ve cevabı durum çubuğuna yaz.
        response = self.hw.set_fan_mode(mode)
        if response == "BAŞARILI":
            if mode == 0:
                self.status_lbl.configure(text="BAŞARILI: Fanlar Turbo Modda!", text_color="#e67e22")
            else:
                self.status_lbl.configure(text="BAŞARILI: Fanlar Otomatik Modda.", text_color="#3498db")
        else:
            # İşlem başarısız olursa uyarı ver (örneğin sudo eksikliği)
            self.status_lbl.configure(text=response, text_color="#e74c3c")

    def _cmd_perf_mode(self):
        self.hw.activate_performance_mode()
        self.status_lbl.configure(text="Sistem OYUN Modunda çalıştırıldı.", text_color="#e74c3c")
        
    def _cmd_daily_mode(self):
        self.hw.activate_daily_mode()
        self.status_lbl.configure(text="Sistem GÜNLÜK Modda çalıştırıldı.", text_color="#2ecc71")
    
    def _cmd_kill_games(self):
        """Oyunları kapatma butonunun aksiyonu."""
        self.hw.kill_games()
        self.status_lbl.configure(text="Oyun kapatma komutları gönderildi.", text_color="#34495e")
        
    def _toggle_theme(self):
        """Temayı (Dark/Light) butonla çok kolay çevirmemize yarayan CTK özelliği."""
        current = ctk.get_appearance_mode()
        if current == "Dark":
            ctk.set_appearance_mode("Light")
        else:
            ctk.set_appearance_mode("Dark")


# ==============================================================================
# ANA ÇALIŞTIRMA BLOĞU
# ==============================================================================
if __name__ == "__main__":
    # Eğer bu dosya dışarıdan import edilmiyorsa, direkt çalıştırılmış demektir.
    app = VictusApp()
    app.mainloop()
