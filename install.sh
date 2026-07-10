#!/bin/bash
set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# Victus Command Center - Kurulum Betiği
echo "====================================="
echo "Victus Command Center Kurulumu"
echo "====================================="

# Root yetkisi kontrolü
if [ "$EUID" -ne 0 ]; then
  echo "Lütfen bu betiği 'sudo ./install.sh' şeklinde root yetkisiyle çalıştırın."
  exit 1
fi

echo "[*] Gerekli Python paketleri kuruluyor..."
apt-get update && apt-get install -y python3-pip python3-tk 2>/dev/null || \
    dnf install -y python3-pip python3-tkinter 2>/dev/null || \
    pacman -Sy --noconfirm python-pip tk 2>/dev/null || true
pip3 install -r "$SCRIPT_DIR/requirements.txt" --break-system-packages 2>/dev/null || pip3 install -r "$SCRIPT_DIR/requirements.txt"

echo "[*] Kurulum dizini (/opt/VictusApp) oluşturuluyor..."
mkdir -p /opt/VictusApp

echo "[*] Dosyalar kopyalanıyor..."
cp "$SCRIPT_DIR/victus_fan.py" /opt/VictusApp/
cp "$SCRIPT_DIR/victus_icon.png" /opt/VictusApp/
chmod 755 /opt/VictusApp/victus_fan.py
chmod 644 /opt/VictusApp/victus_icon.png

echo "[*] Masaüstü kısayolu (Desktop Entry) ekleniyor..."
cp "$SCRIPT_DIR/victus-fan.desktop" /usr/share/applications/
chmod 644 /usr/share/applications/victus-fan.desktop

# ==============================================================================
# GÜVENLİK: Eski Polkit politikasını kaldır (artık gerekli değil)
# ==============================================================================
echo "[*] Eski Polkit politikası temizleniyor..."
POLKIT_FILE="/usr/share/polkit-1/actions/com.victus.fancontrol.policy"
if [ -f "$POLKIT_FILE" ]; then
    rm -f "$POLKIT_FILE"
    echo "    → Eski Polkit dosyası kaldırıldı: $POLKIT_FILE"
else
    echo "    → Eski Polkit dosyası bulunamadı (zaten temiz)."
fi

# ==============================================================================
# GÜVENLİK: victus grubu oluştur ve kullanıcıyı ekle
# ==============================================================================
echo "[*] 'victus' grubu oluşturuluyor..."
groupadd -f victus
echo "    → 'victus' grubu hazır."

if [ -n "$SUDO_USER" ]; then
    usermod -aG victus "$SUDO_USER"
    echo "    → '$SUDO_USER' kullanıcısı 'victus' grubuna eklendi."
else
    echo "    ⚠️  SUDO_USER tespit edilemedi. Lütfen elle çalıştırın: sudo usermod -aG victus KULLANICI_ADINIZ"
fi

# ==============================================================================
# GÜVENLİK: Udev kurallarını kur (grup tabanlı izinler: 0660 + victus)
# ==============================================================================
echo "[*] Udev kuralları kuruluyor..."
cp "$SCRIPT_DIR/99-victus-fan.rules" /etc/udev/rules.d/
chmod 644 /etc/udev/rules.d/99-victus-fan.rules
echo "    → Udev kuralları /etc/udev/rules.d/ altına kopyalandı."

# Udev kurallarını hemen etkinleştir
udevadm control --reload-rules
udevadm trigger
echo "    → Udev kuralları yeniden yüklendi ve tetiklendi."

# ==============================================================================
# Eğer eski root sahipliğinde log dosyası varsa sahipliği düzelt
# ==============================================================================
if [ -n "$SUDO_USER" ]; then
    LOG_FILE="/home/$SUDO_USER/.victus_fan.log"
    if [ -f "$LOG_FILE" ]; then
        chown "$SUDO_USER:$SUDO_USER" "$LOG_FILE"
        echo "[*] Log dosyası sahipliği düzeltildi: $LOG_FILE"
    fi
fi

echo "====================================="
echo "Kurulum başarıyla tamamlandı!"
echo ""
echo "GÜVENLİK BİLGİSİ:"
echo "  ✅ 'victus' grubu oluşturuldu ve kullanıcı eklendi."
echo "  ✅ Udev kuralları kuruldu — fan kontrolü grup tabanlı izinlerle çalışır."
echo "  ✅ Uygulama artık normal kullanıcı olarak çalışır (root değil)."
echo "  ✅ Eski Polkit politikası temizlendi."
echo ""
echo "⚠️  ÖNEMLİ: Grup değişikliğinin etkili olması için"
echo "   oturumu kapatıp tekrar açmanız gerekiyor!"
echo ""
echo "Uygulama menüsünden 'Victus Command Center'ı bularak çalıştırabilirsiniz."
echo "====================================="
