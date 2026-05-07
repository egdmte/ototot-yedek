#!/bin/bash
# =============================================================================
# deploy.sh — Windows'tan Pi'ye dosyaları gönder (SCP ile)
#
# Kullanım (Git Bash veya WSL):
#   bash deploy.sh
#
# Gerekli:
#   - Pi'nin IP adresi (varsayılan: 192.168.1.100)
#   - SSH erişimi (pi@<IP>)
# =============================================================================

PI_USER="pi"
PI_IP="${PI_IP:-192.168.1.100}"
PI_DIR="/home/pi/ototot"

echo "========================================"
echo "  Pi'ye Deploy — $PI_USER@$PI_IP"
echo "========================================"

# Hedef dizin oluştur
echo "[1/3] Hedef dizin oluşturuluyor..."
ssh "$PI_USER@$PI_IP" "mkdir -p $PI_DIR"

# Dosyaları gönder
echo "[2/3] Dosyalar kopyalanıyor..."
scp -r \
    main.py config.py controller.py lane.py motor.py events.py \
    logger.py calibrate.py camera.py \
    hsv_tune.py sign_model.json \
    otonom.service setup_service.sh \
    "$PI_USER@$PI_IP:$PI_DIR/"

# Kurulum scriptini çalıştır
echo "[3/3] Servis kurulumu..."
ssh "$PI_USER@$PI_IP" "cd $PI_DIR && sudo bash setup_service.sh"

echo ""
echo "✅ Deploy tamamlandı!"
echo "   Pi'yi yeniden başlat: ssh $PI_USER@$PI_IP 'sudo reboot'"
