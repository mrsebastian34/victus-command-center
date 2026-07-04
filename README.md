# Victus Command Center

HP Victus serisi dizüstü bilgisayarlar için özel olarak geliştirilmiş, Linux üzerinde çalışan fan ve performans kontrol uygulamasıdır. `CustomTkinter` kütüphanesi kullanılarak tasarlanmış modern bir arayüze (GUI) sahiptir.

![Victus Command Center](./victus_icon.png)

## Özellikler

- **Donanım İzleme:** CPU, GPU sıcaklıklarını ve Fan devirlerini anlık olarak izleyebilirsiniz.
- **Fan Kontrolü:** Turbo (Maksimum Hız) ve Otomatik fan modları arasında kolayca geçiş yapabilirsiniz.
- **Akıllı Otomatik Mod:** Sıcaklık belirli bir dereceyi (ör. 80°C) aştığında fanı otomatik olarak Turbo moduna alır. Sıcaklık güvenli seviyeye (ör. 65°C) düştüğünde tekrar Otomatik moduna çevirir.
- **Performans Modları:** Oyun (Yüksek Performans) ve Günlük (Tasarruf) modları arasında geçiş yaparak ekran parlaklığı, güç profili ve ekran kartı (Nvidia/AMD) performans modunu anında ayarlayabilirsiniz.
- **Oyunları Kapatma (Kill Games):** Arka planda takılı kalan oyunları veya ağır işlemleri (Steam, CS2 vb.) tek tuşla güvenli bir şekilde kapatır.

## Sistem Gereksinimleri

- Linux işletim sistemi (Ubuntu, Debian, Fedora, Arch vs.)
- Python 3.x
- `pkexec` (Polkit) – Arayüz üzerinden yönetici yetkileri kullanabilmek için gereklidir.

## Kurulum

Uygulamayı sisteminize tamamen kurmak ve başlatıcı menüsüne eklemek için şu adımları izleyin:

1. Bu depoyu indirin (Clone/Download).
2. Terminali açın ve projenin bulunduğu klasöre girin:
   ```bash
   cd Victus-App
   ```
3. Kurulum betiğini çalıştırılabilir yapın:
   ```bash
   chmod +x install.sh
   ```
4. Kurulum betiğini yönetici yetkisi ile (sudo) çalıştırın:
   ```bash
   sudo ./install.sh
   ```

Kurulum tamamlandıktan sonra, uygulama menünüzden **"Victus Command Center"** uygulamasını aratarak çalıştırabilirsiniz. Fan kontrolleri root yetkisi gerektirdiği için uygulama açılırken bir kereliğine yönetici şifreniz istenecektir.

## Manuel Çalıştırma (Geliştiriciler İçin)

Uygulamayı kurmadan doğrudan çalıştırmak isterseniz, bağımlılıkları yükledikten sonra sudo ile çalıştırabilirsiniz:

```bash
pip3 install -r requirements.txt
sudo python3 victus_fan.py
```

## Lisans ve Uyarılar

Bu uygulama, donanıma doğrudan erişerek `/sys/class/hwmon` dosyalarına yazar. Lütfen sorumluluğun size ait olduğunu unutmayın. Herhangi bir hatalı fan yapılandırması aşırı ısınmaya sebep olabilir.
