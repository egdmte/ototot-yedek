#!/bin/bash
# =============================================================================
# setup_service.sh — Pi'de otomatik başlatma servisini kurar
#
# Kullanım (Pi üzerinde):
#   chmod +x setup_service.sh
#   sudo ./setup_service.sh
# =============================================================================

set -e

PROJE_DIR="/home/oto/Downloads/ototot-yedek-master"
SERVICE_FILE="otonom.service"
SERVICE_PATH="/etc/systemd/system/$SERVICE_FILE"

echo "========================================"
echo "  OTONOM ARAÇ SERVİS KURULUMU"
echo "========================================"

# 1. Servis dosyasını kopyala
if [ ! -f "$PROJE_DIR/$SERVICE_FILE" ]; then
    echo "HATA: $PROJE_DIR/$SERVICE_FILE bulunamadı!"
    echo "Önce projeyi $PROJE_DIR dizinine kopyalayın."
    exit 1
fi

echo "[1/4] Servis dosyası kopyalanıyor..."
cp "$PROJE_DIR/$SERVICE_FILE" "$SERVICE_PATH"

# 2. Daemon yenile
echo "[2/4] Systemd daemon yenileniyor..."
systemctl daemon-reload

# 3. Servisi etkinleştir
echo "[3/4] Servis etkinleştiriliyor (açılışta otomatik başlar)..."
systemctl enable otonom.service

# 4. Durum kontrolü
echo "[4/4] Servis durumu:"
systemctl status otonom.service --no-pager || true

echo ""
echo "========================================"
echo "  KURULUM TAMAMLANDI!"
echo "========================================"
echo ""
echo "Komutlar:"
echo "  sudo systemctl start otonom     → Elle başlat"
echo "  sudo systemctl stop otonom      → Durdur"
echo "  sudo systemctl restart otonom   → Yeniden başlat"
echo "  sudo systemctl status otonom    → Durum"
echo "  journalctl -u otonom -f         → Canlı log"
echo "  sudo systemctl disable otonom   → Otomatik başlatmayı kapat"
echo ""
echo "Pi yeniden başlatıldığında araç otomatik çalışacak."
