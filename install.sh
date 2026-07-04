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
chmod +x /opt/VictusApp/victus_fan.py

echo "[*] Masaüstü kısayolu (Desktop Entry) ekleniyor..."
cp "$SCRIPT_DIR/victus-fan.desktop" /usr/share/applications/
chmod 644 /usr/share/applications/victus-fan.desktop

# pkexec (Polkit) yapılandırması
echo "[*] Polkit (Yetki) kuralları ayarlanıyor..."
cat <<EOF > /usr/share/polkit-1/actions/com.victus.fancontrol.policy
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE policyconfig PUBLIC
 "-//freedesktop//DTD PolicyKit Policy Configuration 1.0//EN"
 "http://www.freedesktop.org/standards/PolicyKit/1/policyconfig.dtd">
<policyconfig>
  <action id="com.victus.fancontrol">
    <description>Run Victus Command Center</description>
    <message>Authentication is required to control HP Victus fans and performance modes</message>
    <defaults>
      <allow_any>auth_admin</allow_any>
      <allow_inactive>auth_admin</allow_inactive>
      <allow_active>auth_admin</allow_active>
    </defaults>
    <annotate key="org.freedesktop.policykit.exec.path">/opt/VictusApp/victus_fan.py</annotate>
    <annotate key="org.freedesktop.policykit.exec.allow_gui">true</annotate>
  </action>
</policyconfig>
EOF

echo "====================================="
echo "Kurulum başarıyla tamamlandı!"
echo "Uygulama menüsünden 'Victus Command Center'ı bularak çalıştırabilirsiniz."
echo "====================================="
