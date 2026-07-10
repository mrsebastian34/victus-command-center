# Güvenlik Politikası (Security Policy)

## Desteklenen Sürümler

| Sürüm | Destek Durumu |
| ----- | ------------- |
| Son sürüm (main dalı) | ✅ Aktif destek |

## Güvenlik Açığı Bildirme

Eğer bu projede bir güvenlik açığı bulduysanız, lütfen **sorumlu bir şekilde** bildirin.

### ⚠️ Lütfen güvenlik açıklarını herkese açık Issue olarak AÇMAYIN.

Bunun yerine **GitHub Security Advisories** kullanın:

1. Bu depodaki [**Security Advisories**](https://github.com/mrsebastian34/victus-command-center/security/advisories/new) sayfasına gidin.
2. **"New draft security advisory"** butonuna tıklayın.
3. Aşağıdaki bilgileri doldurun:
   - Açığın açıklaması
   - Nasıl tetikleneceği (adım adım)
   - Olası etkisi
   - Varsa önerilen düzeltme
4. Advisory'yi gönderin — yalnızca proje sahipleri görebilir.

### Yanıt Süresi

- **İlk yanıt:** 48 saat içinde
- **Durum güncellemesi:** 7 gün içinde
- **Düzeltme yayınlanması:** Ciddiyetine bağlı olarak en kısa sürede

## Güvenlik Tasarımı

Bu uygulama aşağıdaki güvenlik prensipleriyle tasarlanmıştır:

- **En Az Yetki İlkesi (Least Privilege):** GUI normal kullanıcı olarak çalışır. Yalnızca fan kontrol dosyasına yazma işlemi için yetki yükseltmesi yapılır.
- **Shell Injection Koruması:** Tüm harici komutlar `shell=False` ile çalıştırılır. Hiçbir kullanıcı girdisi shell yorumlayıcısından geçmez.
- **Grup Tabanlı Erişim:** Udev kuralları `victus` grubu ile çalışır (0660 izni). Çok kullanıcılı sistemlerde yalnızca yetkili kullanıcılar donanım dosyalarına yazabilir.
- **Path Traversal Koruması:** `_write_sysfs_safe()` fonksiyonu dosya yolunun `/sys/` altında olduğunu `os.path.realpath()` ile doğrular.
- **Girdi Doğrulama (Whitelist):** Fan modu ve sysfs değerleri yalnızca önceden tanımlanmış listedeki değerleri kabul eder.
- **Argüman Enjeksiyonu Koruması:** `killall` komutunda `--` ayracı kullanılarak hedef adlarının bayrak olarak yorumlanması engellenir.
- **Güvenli Fallback:** Udev kuralları kurulu değilse, yalnızca gerekli dosya yazımı için `pkexec tee` kullanılır (`shell=False`).

## Bilinen Riskler

- Bu uygulama donanıma doğrudan erişerek `/sys/class/hwmon` dosyalarına yazar. Hatalı fan yapılandırması aşırı ısınmaya sebep olabilir.
