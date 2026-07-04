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
- **Fan Kontrolü için:** `pkexec` (Polkit) veya `sudo`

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
git clone https://github.com/KULLANICI_ADINIZ/victus-command-center.git
cd victus-command-center
chmod +x install.sh
sudo ./install.sh
```

Kurulum tamamlandıktan sonra uygulama menüsünden **"Victus Command Center"** arayarak çalıştırabilirsiniz.

### Yöntem 2: Manuel Çalıştırma (Geliştirici)

```bash
git clone https://github.com/KULLANICI_ADINIZ/victus-command-center.git
cd victus-command-center
pip3 install -r requirements.txt
sudo python3 victus_fan.py
```

> **Not:** Fan hızı değiştirmek için `sudo` gereklidir. Sıcaklık okuma ve performans modları sudo olmadan da çalışır.

---

## 📁 Proje Yapısı

```
victus-command-center/
├── victus_fan.py        # Ana uygulama — HardwareManager + VictusApp
├── install.sh           # Otomatik kurulum betiği
├── requirements.txt     # Python bağımlılıkları
├── victus-fan.desktop   # Masaüstü kısayolu tanımı
├── victus_icon.png      # Uygulama ikonu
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

---

## 🤝 Katkıda Bulunma

Her türlü katkıya açığız! Yeni özellik, hata düzeltme veya belgelendirme iyileştirmeleri için:

1. Bu depoyu **Fork** edin
2. Yeni bir dal oluşturun: `git checkout -b ozellik/yeni-ozellik-adi`
3. Değişikliklerinizi commit edin: `git commit -m "feat: yeni özellik açıklaması"`
4. Dalınıza push edin: `git push origin ozellik/yeni-ozellik-adi`
5. Bir **Pull Request** açın

---

## ⚠️ Uyarı

Bu uygulama donanıma doğrudan erişerek `/sys/class/hwmon` dosyalarına yazar. Lütfen sorumluluğun size ait olduğunu unutmayın. Hatalı fan yapılandırması aşırı ısınmaya sebep olabilir.

---

## 📄 Lisans

MIT Lisansı — Özgürce kullanabilir, değiştirebilir ve dağıtabilirsiniz.
