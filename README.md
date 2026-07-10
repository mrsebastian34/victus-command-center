# Victus Command Center

<p align="center">
  <img src="./victus_icon.png" alt="Victus Command Center" width="80"/>
</p>

<p align="center">
  <b>HP Victus serisi için geliştirilmiş Linux fan ve performans kontrol arayüzü.</b><br/>
  CustomTkinter tabanlı modern GUI · Akıllı otomatik fan modu · Dinamik sistem tespiti
</p>

---

## ✨ Özellikler

| Özellik | Açıklama |
|---|---|
| 🌡️ **Donanım İzleme** | CPU ve GPU sıcaklıklarını, fan devirlerini gerçek zamanlı gösterir |
| 🌀 **Fan Kontrolü** | Turbo (Maksimum Hız) ve Otomatik modları arasında tek tuşla geçiş |
| 🧠 **Akıllı Otomatik Mod** | 80°C üstünde turbo devreye girer, 65°C altında otomatiğe döner |
| 🎮 **Performans Modları** | Oyun (Yüksek Güç) ve Günlük (Tasarruf) modları |
| 🔍 **Otomatik Sistem Tespiti** | Açılışta GPU, parlaklık aracı ve güç profil yöneticisini algılar |
| ❌ **Kill Games** | Steam, CS2 ve benzeri oyunları tek tuşla güvenli kapatır |
| 🎨 **Tema Desteği** | Koyu / Açık tema geçişi |

---

## 🔒 Güvenlik

Bu uygulama güvenlik odaklı tasarlanmıştır:

- **Root olarak çalışmaz:** GUI normal kullanıcı yetkisiyle çalışır. Yalnızca fan kontrol dosyasına yazma için minimal yetki yükseltmesi yapılır.
- **Shell injection koruması:** Tüm harici komutlar `shell=False` ile çalıştırılır.
- **Udev kuralları:** Tüm uygulamayı root yapmak yerine, yalnızca gerekli donanım dosyalarına yazma izni verilir.
- **Girdi doğrulama:** Fan modu gibi parametreler yalnızca bilinen değerleri kabul eder.

Güvenlik açığı bulduysanız lütfen [SECURITY.md](SECURITY.md) dosyasındaki talimatları izleyin.

---

## 🔍 Otomatik Sistem Tespiti Nasıl Çalışır?

Uygulama her açılışta sisteminizi tarar ve bulduğu araçlara göre doğru komutları otomatik seçer:

- **GPU:** `amdgpu`, `radeon`, `nvidia`, `i915` (Intel) — hwmon sürücüsünden okunur
- **Parlaklık:** `brightnessctl` → `light` → `xbacklight` sırasıyla aranır
- **Güç Profili:** `powerprofilesctl` (GNOME/Ubuntu) veya `tuned-adm` (Fedora/RHEL)
- **Fan Kontrolü:** HP'ye özgü `/sys/class/hwmon/hwmon*/pwm1_enable` dosyası aranır

Eğer sisteminizde bir araç yüklü değilse ilgili işlem sessizce atlanır — hiçbir şey çökmez.

> ⚠️ **Fan Kontrolü Sadece HP Victus Serisi İçin Çalışır.**
> Desteklenmeyen sistemlerde fan butonları otomatik olarak kilitlenir ve kullanıcıya açıklayıcı bir mesaj gösterilir. Diğer özellikler (sıcaklık izleme, performans modları, Kill Games) tüm Linux sistemlerinde çalışır.

---

## 🖥️ Sistem Gereksinimleri

- **İşletim Sistemi:** Linux (Ubuntu, Fedora, Debian, Arch, openSUSE, vb.)
- **Python:** 3.8 veya üstü
- **Zorunlu:** `python3-tk` (Tkinter)

### Önerilen Araçlar (Otomatik Algılanır)
```
brightnessctl    # Parlaklık kontrolü için
powerprofilesctl # Güç profili için (GNOME Power Profiles)
nvidia-settings  # Nvidia GPU için
```

---

## 🚀 Kurulum

### Yöntem 1: Otomatik Kurulum (Tavsiye Edilen)

```bash
git clone https://github.com/mrsebastian34/victus-command-center.git
cd victus-command-center
chmod +x install.sh
sudo ./install.sh
```

Kurulum tamamlandıktan sonra uygulama menüsünden **"Victus Command Center"** arayarak çalıştırabilirsiniz. **Şifre sormaz** — udev kuralları sayesinde fan kontrolü normal kullanıcı olarak çalışır.

### Yöntem 2: Manuel Çalıştırma (Geliştirici)

```bash
git clone https://github.com/mrsebastian34/victus-command-center.git
cd victus-command-center
pip3 install -r requirements.txt
python3 victus_fan.py
```

> **Not:** Kurulum yapılmadıysa fan modu değiştirirken şifre penceresi açılır (pkexec). Sıcaklık okuma ve performans modları şifre gerektirmez.

---

## 📁 Proje Yapısı

```
victus-command-center/
├── victus_fan.py          # Ana uygulama — HardwareManager + VictusApp
├── install.sh             # Otomatik kurulum betiği
├── 99-victus-fan.rules    # Udev kuralları (fan dosyası izinleri)
├── requirements.txt       # Python bağımlılıkları
├── victus-fan.desktop     # Masaüstü kısayolu tanımı
├── victus_icon.png        # Uygulama ikonu
├── SECURITY.md            # Güvenlik politikası
├── LICENSE                # MIT Lisansı
└── .gitignore
```

---

## 🧩 Mimari

Uygulama iki ana sınıfa ayrılmıştır:

```
HardwareManager          VictusApp (GUI)
─────────────────        ──────────────────
detect_system_caps() ──► Tespit sonuçlarını göster
read_sensors()       ──► Sıcaklık / RPM etiketlerini güncelle
set_fan_mode()       ──► Turbo / Otomatik buton aksiyonu
activate_perf_mode() ──► Oyun Modu butonu
activate_daily_mode()──► Günlük Mod butonu
kill_games()         ──► Kill Games butonu
```

### Güvenlik Mimarisi

```
Kullanıcı tıklama → VictusApp (normal kullanıcı)
                       │
                       ▼
                  HardwareManager
                       │
          ┌────────────┼────────────┐
          ▼            ▼            ▼
   Sensör okuma   Fan yazma    Komut çalıştırma
   (doğrudan)     (udev veya   (shell=False)
                   pkexec tee)
```

---

## 🤝 Katkıda Bulunma

Her türlü katkıya açığız! Yeni özellik, hata düzeltme veya belgelendirme iyileştirmeleri için:

1. Bu depoyu **Fork** edin
2. Yeni bir dal oluşturun: `git checkout -b ozellik/yeni-ozellik-adi`
3. Değişikliklerinizi commit edin: `git commit -m "feat: yeni özellik açıklaması"`
4. Dalınıza push edin: `git push origin ozellik/yeni-ozellik-adi`
5. Bir **Pull Request** açın

> 🔒 **Güvenlik açığı bulduysanız** lütfen Issue açmak yerine [GitHub Security Advisories](https://github.com/mrsebastian34/victus-command-center/security/advisories/new) üzerinden gizli bildirim yapın.

### 🔏 GPG İmzalı Commit (Önerilen)

Commit'lerinizin gerçekten sizden geldiğini doğrulamak için GPG imzası kullanmanızı öneririz:

```bash
# 1. GPG anahtarı oluştur
gpg --full-generate-key

# 2. Anahtar ID'ni bul
gpg --list-secret-keys --keyid-format=long

# 3. Git'e kaydet (ID'yi kendi anahtarınla değiştir)
git config --global user.signingkey <ANAHTAR_ID>

# 4. Otomatik imzalama aç
git config --global commit.gpgsign true

# 5. Genel anahtarı GitHub'a ekle:
#    GitHub → Settings → SSH and GPG keys → New GPG key
gpg --armor --export <ANAHTAR_ID>
```

---

## ⚠️ Uyarı

Bu uygulama donanıma doğrudan erişerek `/sys/class/hwmon` dosyalarına yazar. Lütfen sorumluluğun size ait olduğunu unutmayın. Hatalı fan yapılandırması aşırı ısınmaya sebep olabilir.

---

## 📄 Lisans

MIT Lisansı — Özgürce kullanabilir, değiştirebilir ve dağıtabilirsiniz.
