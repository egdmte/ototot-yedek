# =============================================================================
# main.py  —  Otonom şerit takip ana giriş noktası (BASİT VERSİYON)
#
# Özellikler:
#   - Web sitesi YOK (sadece CMD/terminal)
#   - GG veya EZ yazıncaaraç başlar (yeşil ışık simüle)
#   - SPACE (boşluk) tuşu = HEMEN başlat (anında, tek tuş)
#   - Q tuşu = programdan çık
#   - GPIO 16 buton kaldırıldı
#
# Kullanım: python main.py
# =============================================================================
import json
import os
import signal
import sys
import termios
import threading
import time
import tty

import cv2
import numpy as np

# Kamera: Pi'de picamera2, geliştirme/test için OpenCV VideoCapture
try:
    from picamera2 import Picamera2
    _USE_PICAMERA = True
except ImportError:
    _USE_PICAMERA = False
    print("[main] picamera2 bulunamadı — OpenCV VideoCapture kullanılıyor (geliştirme modu)")

# GPIO buton: Pi'de gpiozero.Button, yoksa sessizce skip (geliştirme modu).
# Bu try/except sayesinde Pi olmadan da kod çalışır; buton beklenmez.
try:
    from gpiozero import Button as _GpioButton
    _HAS_BUTTON = True
except ImportError:
    _GpioButton = None  # type: ignore[assignment]
    _HAS_BUTTON = False

from config import (
    WIDTH, HEIGHT,
    CROSSWALK_WAIT_SEC, HEMZEMIN_WAIT_SEC,
    SPEED_BUMP_SLOW_SEC, SPEED_BUMP_SPEED,
    APPROACH_SPEED, APPROACH_TIMEOUT_SEC,
    CAMERA_BGR_OUTPUT, CAMERA_ROTATE_180, SHOW_PREVIEW,
    LANE_LOST_TURN_SEC, LANE_LOST_TURN_BIAS,
    LANE_CORRECT_SEC, LANE_CORRECT_BIAS,
    WALL_WHITE_RATIO, WALL_STEER_FORCE,
    SEG_LONG_1_SEC, SEG_LONG_SEC, SEG_TURN_SEC,
    SEG_CONNECTOR_SEC, SEG_TURN_BIAS,
    SEG_PARK_STRAIGHT_SEC, SEG_PARK_STEER_SEC,
    SEG_PARK_STEER_BIAS_R, SEG_PARK_STEER_BIAS_L,
    PARK_SPEED,
    BASE_SPEED, MIN_SPEED, MAX_SPEED, K_SPEED,
    ROUTE_FILE,
    GROUND_LIGHT_ROI_TOP, GROUND_LIGHT_ROI_BOTTOM,
    CMD_FILE, CMD_POLL_SEC,
    HEADLESS_AUTO_MODE
)
from controller import PDController
from events import EventDetector
from lane import LaneDetector
from logger import ErrorLogger
from motor import MotorDriver


# ---------------------------------------------------------------------------
# Kamera sarmalayıcı
# ---------------------------------------------------------------------------
class _Camera:
    def __init__(self):
        self._latest:  np.ndarray | None = None
        self._lock    = threading.Lock()
        self._running = True

        if _USE_PICAMERA:
            self._pi = Picamera2()
            cfg = self._pi.create_preview_configuration(
                main={"format": "RGB888", "size": (WIDTH, HEIGHT)},
                buffer_count=4,          # starvation önleme
            )
            self._pi.configure(cfg)
            self._pi.start()
            time.sleep(2)                # AWB ısınma
            threading.Thread(target=self._loop, daemon=True).start()
        else:
            self._cv = cv2.VideoCapture(0)
            self._cv.set(cv2.CAP_PROP_FRAME_WIDTH,  WIDTH)
            self._cv.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)

    def _loop(self) -> None:
        """Kameradan sürekli kare çeken arka plan thread'i.

        Ana döngü ne kadar yavaş işlerse işlesin kamera pipeline'ı
        boşta kalmaz; buffer I/O hatası önlenir.
        """
        while self._running:
            try:
                frame = self._pi.capture_array()
                # Pi 5 / yeni libcamera: RGB888 bazen XRGB8888 (4 kanal) gelir
                if frame.ndim == 3 and frame.shape[2] == 4:
                    frame = frame[:, :, :3]
                frame = frame.copy()     # DMA buffer sahipliğini al
                if CAMERA_BGR_OUTPUT:
                    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                if CAMERA_ROTATE_180:
                    frame = cv2.rotate(frame, cv2.ROTATE_180)
                with self._lock:
                    self._latest = frame
            except Exception:
                pass

    def capture(self) -> np.ndarray:
        if _USE_PICAMERA:
            with self._lock:
                if self._latest is not None:
                    return self._latest
            return np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
        else:
            ret, frame = self._cv.read()
            if not ret:
                return np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            if CAMERA_ROTATE_180:
                frame = cv2.rotate(frame, cv2.ROTATE_180)
            return frame

    def stop(self):
        self._running = False
        if _USE_PICAMERA:
            time.sleep(0.1)
            self._pi.stop()
        else:
            self._cv.release()


# ---------------------------------------------------------------------------
# Bileşenler
# ---------------------------------------------------------------------------
camera         = _Camera()
lane_detector  = LaneDetector()
controller     = PDController()
motor          = MotorDriver()
logger         = ErrorLogger()
event_detector = EventDetector()


# ---------------------------------------------------------------------------
# Global durum değişkenleri
# ---------------------------------------------------------------------------
_running         = True
_state           = 'BEKLIYOR'
_state_timer     = 0.0
_ovt_phase       = 0
_lane_lost_time: float | None = None   # şerit kayıp failsafe zamanlayıcısı

# Yarış zaman tracking (Görev/PDF 4.4: 240 sn üst sınır + bitirme katsayısı)
_race_start_time: float | None = None
_finish_printed       = False
_time_warning_printed = False

# Tabela tabanlı sollama yasağı
_NO_OVERTAKE_SEC = 8.0          # sollamabam tabelası sonrası yasak süresi
_no_overtake_until: float = 0.0 # bu zamana kadar sollama yapma

# QoL sabitler
MAX_CONSECUTIVE_ERRORS = 30   # ardışık bu kadar hata sonrası çık
STATUS_PRINT_INTERVAL  = 2.0  # sn — durum satırı yazdırma aralığı
RACE_TIME_LIMIT_SEC    = 240.0 # Kural 4.4 — maksimum yarış süresi

# Rota kayıt / oynatma
_learn_mode  = False   # L tuşu ile açılır — her SURUYOR karesini kaydeder
_replay_mode = False   # P tuşu ile açılır — kaydı oynatır
_wall_fc     = 0       # duvar kontrolü için kare sayacı

# Segment sürüş modu
_segment_mode = False  # N tuşu ile açılır — pist segmentlerini sırayla sürer
_seg_phase    = 0      # mevcut segment fazı
_seg_timer    = 0.0    # faz başlangıç zamanı
_plate_seen   = False  # kırmızı plaka en az bir kez görüldü mü

# Tek taraf şerit kayıp düzeltme
_lane_corr_until = 0.0  # bu zamana kadar düzeltme modu aktif
_lane_corr_dir   = 0    # +1 sağa dön, -1 sola dön

# Segment faz isimleri (durum çıktısı için)
_SEG_PHASE_NAMES = {
    0:  "Düzlük1",
    1:  "SağU1",
    2:  "400mm",
    3:  "SağU2",
    4:  "Düzlük2",
    5:  "SolU",
    6:  "Düzlük4",
    7:  "ParkD1",
    8:  "ParkSağa",
    9:  "ParkD2",
    10: "ParkSola",
    11: "ParkD3+tara",
    12: "RenkTakip",
}


# ---------------------------------------------------------------------------
# Rota kaydedici / oynatıcı
# ---------------------------------------------------------------------------
class _RouteRecorder:
    """SURUYOR halindeki motor komutlarını (dt, sol, sağ) olarak kaydeder."""
    def __init__(self):
        self._log: list = []
        self._last_t: float | None = None

    def record(self, t: float, left: float, right: float) -> None:
        dt = 0.0 if self._last_t is None else round(t - self._last_t, 4)
        self._last_t = t
        self._log.append([dt, round(left, 1), round(right, 1)])

    def save(self) -> None:
        if not self._log:
            print("[route] Boş kayıt — dosyaya yazılmadı")
            return
        path = os.path.join(os.path.dirname(__file__), ROUTE_FILE)
        with open(path, 'w') as f:
            json.dump(self._log, f)
        print(f"[route] {len(self._log)} komut kaydedildi → {path}")


class _RoutePlayer:
    """Kaydedilmiş rota komutlarını sırayla oynatır."""
    def __init__(self):
        path = os.path.join(os.path.dirname(__file__), ROUTE_FILE)
        with open(path) as f:
            self._log: list = json.load(f)
        self._idx = 0
        self._acc = 0.0
        print(f"[route] {len(self._log)} komut yüklendi ← {path}")

    def step(self, dt: float) -> tuple[float, float] | None:
        """dt saniye geçti; mevcut (sol, sağ) PWM değerini döndürür.
        Log bittiyse None döner."""
        if self._idx >= len(self._log):
            return None
        self._acc += dt
        entry = self._log[self._idx]
        if self._acc >= entry[0]:
            self._idx += 1
            self._acc = 0.0
        return (entry[1], entry[2]) if self._idx < len(self._log) else None

    @property
    def finished(self) -> bool:
        return self._idx >= len(self._log)


def _detect_red_plate(frame: np.ndarray) -> tuple[int, int] | None:
    """Kırmızı plakayı tespit eder. (cx, alan) döndürür, bulamazsa None."""
    hsv  = cv2.cvtColor(frame, cv2.COLOR_RGB2HSV)
    m1   = cv2.inRange(hsv, np.array(RED_HSV_LOW1),  np.array(RED_HSV_HIGH1))
    m2   = cv2.inRange(hsv, np.array(RED_HSV_LOW2),  np.array(RED_HSV_HIGH2))
    mask = cv2.bitwise_or(m1, m2)
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        return None
    best = max(cnts, key=cv2.contourArea)
    area = cv2.contourArea(best)
    if area < PARK_PLATE_MIN_AREA:
        return None
    x, y, w, h = cv2.boundingRect(best)
    return (x + w // 2, int(area))


def _run_segment_drive(now: float, frame: np.ndarray) -> None:
    """
    Serpantin pist:
      Faz 0  Düzlük 1 (tam − 1 yol genişliği)
      Faz 1  Sağ U-dönüş 1
      Faz 2  ~400 mm konnektör
      Faz 3  Sağ U-dönüş 2
      Faz 4  Düzlük 2
      Faz 5  Sol U-dönüş
      Faz 6  Düzlük 4
      Faz 7  Park düz 1 (2 sn)
      Faz 8  Park sağa
      Faz 9  Park düz 2 (2 sn)
      Faz 10 Park sola
      Faz 11 Park düz 3 (2 sn) + renk tara
      Faz 12 Renk ortala → kaybolunca DUR
    """
    global _seg_phase, _seg_timer, _segment_mode, _plate_seen
    elapsed = now - _seg_timer

    if _seg_phase == 0:      # ── Düzlük 1
        motor.set_speed(STRAIGHT_SPEED, STRAIGHT_SPEED)
        if elapsed >= SEG_LONG_1_SEC:
            _seg_phase = 1;  _seg_timer = now
            print("[seg] Faz 1 → Sağ U-dönüş 1")

    elif _seg_phase == 1:    # ── Sağ U-dönüş 1
        motor.set_speed(*_apply_dir(STRAIGHT_SPEED + SEG_TURN_BIAS,
                                    STRAIGHT_SPEED - SEG_TURN_BIAS))
        if elapsed >= SEG_TURN_SEC:
            _seg_phase = 2;  _seg_timer = now
            print("[seg] Faz 2 → 400 mm konnektör")

    elif _seg_phase == 2:    # ── 400 mm konnektör
        motor.set_speed(STRAIGHT_SPEED, STRAIGHT_SPEED)
        if elapsed >= SEG_CONNECTOR_SEC:
            _seg_phase = 3;  _seg_timer = now
            print("[seg] Faz 3 → Sağ U-dönüş 2")

    elif _seg_phase == 3:    # ── Sağ U-dönüş 2
        motor.set_speed(*_apply_dir(STRAIGHT_SPEED + SEG_TURN_BIAS,
                                    STRAIGHT_SPEED - SEG_TURN_BIAS))
        if elapsed >= SEG_TURN_SEC:
            _seg_phase = 4;  _seg_timer = now
            print("[seg] Faz 4 → Düzlük 2")

    elif _seg_phase == 4:    # ── Düzlük 2
        motor.set_speed(STRAIGHT_SPEED, STRAIGHT_SPEED)
        if elapsed >= SEG_LONG_SEC:
            _seg_phase = 5;  _seg_timer = now
            print("[seg] Faz 5 → Sol U-dönüş")

    elif _seg_phase == 5:    # ── Sol U-dönüş
        motor.set_speed(*_apply_dir(STRAIGHT_SPEED - SEG_TURN_BIAS,
                                    STRAIGHT_SPEED + SEG_TURN_BIAS))
        if elapsed >= SEG_TURN_SEC:
            _seg_phase = 6;  _seg_timer = now
            print("[seg] Faz 6 → Düzlük 4")

    elif _seg_phase == 6:    # ── Düzlük 4
        motor.set_speed(STRAIGHT_SPEED, STRAIGHT_SPEED)
        if elapsed >= SEG_LONG_SEC:
            _seg_phase = 7;  _seg_timer = now
            print("[seg] Faz 7 → Park düz 1")

    elif _seg_phase == 7:    # ── Park: düz 1
        motor.set_speed(*_apply_dir(PARK_SPEED, PARK_SPEED))
        if elapsed >= SEG_PARK_STRAIGHT_SEC:
            _seg_phase = 8;  _seg_timer = now
            print("[seg] Faz 8 → Park sağa")

    elif _seg_phase == 8:    # ── Park: sağa
        motor.set_speed(*_apply_dir(PARK_SPEED + SEG_PARK_STEER_BIAS_R,
                                    PARK_SPEED - SEG_PARK_STEER_BIAS_R))
        if elapsed >= SEG_PARK_STEER_SEC:
            _seg_phase = 9;  _seg_timer = now
            print("[seg] Faz 9 → Park düz 2")

    elif _seg_phase == 9:    # ── Park: düz 2
        motor.set_speed(*_apply_dir(PARK_SPEED, PARK_SPEED))
        if elapsed >= SEG_PARK_STRAIGHT_SEC:
            _seg_phase = 10;  _seg_timer = now
            print("[seg] Faz 10 → Park sola")

    elif _seg_phase == 10:   # ── Park: sola
        motor.set_speed(*_apply_dir(PARK_SPEED + SEG_PARK_STEER_BIAS_L,
                                    PARK_SPEED - SEG_PARK_STEER_BIAS_L))
        if elapsed >= SEG_PARK_STEER_SEC:
            _seg_phase = 11;  _seg_timer = now
            _plate_seen = False
            print("[seg] Faz 11 → Park düz 3 + renk tara")

    elif _seg_phase == 11:   # ── Park: düz 3 + renk tara
        marker = _detect_red_plate(frame)
        if marker is not None:
            _plate_seen = True
            _seg_phase  = 12;  _seg_timer = now
            print(f"[seg] Faz 12 → Renk görüldü cx={marker[0]}")
        else:
            motor.set_speed(*_apply_dir(PARK_SPEED, PARK_SPEED))
            if elapsed >= SEG_PARK_STRAIGHT_SEC:
                motor.brake()
                _segment_mode = False;  _seg_phase = 0
                print("[seg] ⚠️  Park rengi bulunamadı — duruldu")

    elif _seg_phase == 12:   # ── Renk ortala → kaybolunca DUR
        marker = _detect_red_plate(frame)
        if marker is None:
            motor.brake()
            _segment_mode = False;  _seg_phase = 0
            print("[seg] ✅ Renk kayboldu — PARK TAMAMLANDI")
        else:
            fw    = frame.shape[1]
            err   = marker[0] - fw // 2
            steer = int(PARK_PLATE_KP * err)
            motor.set_speed(*_apply_dir(PARK_SPEED + steer, PARK_SPEED - steer))


def _check_wall(frame: np.ndarray) -> int | None:
    """Frame'in sol/sağ yarısında duvar beyazı var mı kontrol eder.
    2 kareden birinde çalışır (performans).
    Döndürür: +WALL_STEER_FORCE (sola yaslan → sağa git),
              -WALL_STEER_FORCE (sağa yaslan → sola git),
              None (temiz).
    """
    hsv = cv2.cvtColor(frame, cv2.COLOR_RGB2HSV)
    v, s = hsv[:, :, 2], hsv[:, :, 1]
    white = ((v > 210) & (s < 40)).astype(np.float32)
    h, w  = white.shape
    mid   = w // 2
    left_r  = white[:, :mid].mean()
    right_r = white[:, mid:].mean()
    if left_r  > WALL_WHITE_RATIO:
        return  WALL_STEER_FORCE   # sol dolu → sağa çevir
    if right_r > WALL_WHITE_RATIO:
        return -WALL_STEER_FORCE   # sağ dolu → sola çevir
    return None


# ---------------------------------------------------------------------------
# Yardım çıktısı
# ---------------------------------------------------------------------------
def _print_help() -> None:
    """Tüm klavye kontrollerini ekrana yazar. H tuşu ile tetiklenir."""
    print()
    print("[main] ╔══════════════════════════════════════════════════════╗")
    print("[main] ║   OTONOM ARAÇ — KONTROL TUŞLARI                          ║")
    print("[main] ╠══════════════════════════════════════════════════════╣")
    print("[main] ║  BAŞLATMA                                                ║")
    print("[main] ║    Yeşil ışık otomatik (yer yansıması) — BAŞKA YOK     ║")
    print("[main] ╠══════════════════════════════════════════════════════╣")
    print("[main] ║  MODLAR  (toggle)                                        ║")
    print("[main] ║    L  → Rota kayıt modu                                  ║")
    print("[main] ║    P  → Rota oynatma modu                                ║")
    print("[main] ║    N  → Segment sürüş modu (toggle, Faz 0'dan)            ║")
    print("[main] ╠══════════════════════════════════════════════════════╣")
    print("[main] ║  FAZ SEÇİMİ (anında checkpoint'ten başlatır)             ║")
    print("[main] ║    0 = Düzlük1   1 = SağU1     2 = 400mm   3 = SağU2    ║")
    print("[main] ║    4 = Düzlük2   5 = SolU      6 = Düzlük4 7 = ParkD1   ║")
    print("[main] ║    8 = ParkSağa  9 = ParkD2     A = ParkSola             ║")
    print("[main] ║    B = ParkD3+tara              C = RenkTakip            ║")
    print("[main] ╠══════════════════════════════════════════════════════╣")
    print("[main] ║  YARIŞ GÜNÜ DIŞ KOMUT (SSH ile)                          ║")
    print("[main] ║    echo 6    > /tmp/otonom_cmd   # Faz 6'dan başlat       ║")
    print("[main] ║    echo stop > /tmp/otonom_cmd   # iptal                  ║")
    print("[main] ║    echo green> /tmp/otonom_cmd   # yeşil ışık simüle        ║")
    print("[main] ╠══════════════════════════════════════════════════════╣")
    print("[main] ║  GENEL                                                   ║")
    print("[main] ║    H  → Bu yardımı göster                                ║")
    print("[main] ║    Q  → Programdan çık                                   ║")
    print("[main] ║    Ctrl+C → Acil durdurma                                ║")
    print("[main] ╚══════════════════════════════════════════════════════╝")
    print()


# ---------------------------------------------------------------------------
# Yardımcı: faz seçimi (klavye / dosya — her ikisinin ortak mantığı)
# ---------------------------------------------------------------------------
def _start_segment_at_phase(phase: int, source: str) -> None:
    """Verilen fazdan segment moda geçirir, timer'ı reset eder."""
    global _segment_mode, _seg_phase, _seg_timer, _learn_mode, _replay_mode
    if not (0 <= phase <= 12):
        print(f"[{source}] Geçersiz faz: {phase} (0-12 aralığında olmalı)")
        return
    _segment_mode = True
    _seg_phase    = phase
    _seg_timer    = time.time()
    _learn_mode   = False
    _replay_mode  = False
    name = _SEG_PHASE_NAMES.get(phase, '?')
    print(f"[{source}] FAZ {phase} ({name}) başlatıldı 🗺️")


# ---------------------------------------------------------------------------
# Dosya tabanlı komut dinleyici (yarış günü SSH ile uzaktan kontrol)
# ---------------------------------------------------------------------------
def file_command_listener() -> None:
    """`/tmp/otonom_cmd` dosyasını polling ile dinler.

    Komutlar:
      "0"-"12"  → segment moda gir, o fazdan başla
      "stop"    → segment iptal
      "green"   → yeşil ışığı manuel simüle et
    """
    global _segment_mode, _seg_phase, _manual_green
    while _running:
        try:
            if os.path.exists(CMD_FILE):
                with open(CMD_FILE) as f:
                    raw = f.read().strip().lower()
                try:
                    os.unlink(CMD_FILE)
                except OSError:
                    pass
                if not raw:
                    pass
                elif raw in ('stop', 'cancel', 'iptal'):
                    _segment_mode = False
                    motor.brake()
                    print("[cmd] Segment iptal edildi (file)")
                elif raw == 'green':
                    _manual_green = True
                    print("[cmd] Yeşil ışık simüle edildi (file)")
                elif raw.lstrip('-').isdigit():
                    _start_segment_at_phase(int(raw), 'cmd')
                else:
                    print(f"[cmd] Bilinmeyen komut: '{raw}'")
        except Exception as e:
            print(f"[cmd] Hata: {e}")
        time.sleep(CMD_POLL_SEC)


# ---------------------------------------------------------------------------
# Klavye dinleme thread'i (raw mode — tek tuş)
# ---------------------------------------------------------------------------
def keyboard_listener():
    """Ayrı thread'de klavye dinler (mod toggles + faz seçimi)."""
    global _running, _learn_mode, _replay_mode, _segment_mode, _seg_phase, _seg_timer
    
    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    
    try:
        # cbreak mode — tek tuş okuma (ENTER gerekli değil)
        tty.setcbreak(fd)

        while _running:
            ch = sys.stdin.read(1)
            
            if not ch:
                continue
            
            # Çıkış tuşu
            if ch == 'q' or ch == 'Q':
                print("\n[KLAVYE] Q basıldı — Çıkılıyor...")
                _running = False
                break
            
            # L = kayıt modu aç/kapat
            if ch.upper() == 'L':
                _learn_mode = not _learn_mode
                _replay_mode = False
                print(f"\n[route] KAYIT MODU: {'AÇIK 🔴' if _learn_mode else 'KAPALI'}")

            # P = oynatma modu aç/kapat
            if ch.upper() == 'P':
                _replay_mode = not _replay_mode
                _learn_mode = False
                print(f"\n[route] OYNATMA MODU: {'AÇIK ▶️' if _replay_mode else 'KAPALI'}")

            # N = segment sürüş modu başlat / iptal
            if ch.upper() == 'N':
                _segment_mode = not _segment_mode
                if _segment_mode:
                    _seg_phase = 0
                    _seg_timer = time.time()
                    _learn_mode = False
                    _replay_mode = False
                    print("\n[seg] SEGMENT MODU BAŞLADI 🗺️  (N = iptal)")
                else:
                    controller.reset()  # PD durumunu temizle, normal sürüşe dön
                    print("\n[seg] Segment modu iptal edildi")

            # H = yardım
            if ch.upper() == 'H':
                _print_help()

            # 0-9 = direkt faz seçimi (anında segment moda geç)
            if ch.isdigit():
                _start_segment_at_phase(int(ch), 'klavye')

            # A/B/C = fazlar 10/11/12
            phase_letter_map = {'A': 10, 'B': 11, 'C': 12}
            if ch.upper() in phase_letter_map:
                _start_segment_at_phase(phase_letter_map[ch.upper()], 'klavye')
    
    except Exception as e:
        print(f"\n[KLAVYE] Hata: {e}")
    finally:
        # Terminal'i normal moda döndür
        try:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Yön yardımcısı
# ---------------------------------------------------------------------------
def _apply_dir(left: float, right: float) -> tuple:
    """Direksiyon değerlerini motorlara uygulamaya hazırla."""
    return left, right


# ---------------------------------------------------------------------------
# Sollama alt durum makinesi (3 aşamalı)
# ---------------------------------------------------------------------------
def _run_overtaking(error, now: float) -> None:
    global _state, _ovt_phase, _state_timer
    
    elapsed = now - _state_timer
    
    if _ovt_phase == 0:
        eff_error = (error or 0) - OVERTAKING_STEER_BIAS
        l, r = controller.compute(eff_error)
        scale = OVERTAKING_SPEED / max(abs(l), abs(r), 1)
        motor.set_speed(*_apply_dir(l * scale, r * scale))
        if elapsed >= OVERTAKING_CROSS_SEC:
            _ovt_phase = 1
            _state_timer = now
    elif _ovt_phase == 1:
        l, r = controller.compute(error or 0)
        scale = OVERTAKING_SPEED / max(abs(l), abs(r), 1)
        motor.set_speed(*_apply_dir(l * scale, r * scale))
        if elapsed >= OVERTAKING_PASS_SEC:
            _ovt_phase = 2
            _state_timer = now
    elif _ovt_phase == 2:
        eff_error = (error or 0) + OVERTAKING_STEER_BIAS
        l, r = controller.compute(eff_error)
        scale = OVERTAKING_SPEED / max(abs(l), abs(r), 1)
        motor.set_speed(*_apply_dir(l * scale, r * scale))
        if elapsed >= OVERTAKING_RETURN_SEC:
            _state = 'SURUYOR'
            _ovt_phase = 0
            controller.reset()


# ---------------------------------------------------------------------------
# Park etme
# ---------------------------------------------------------------------------
def _run_parking(frame: np.ndarray, error) -> None:
    global _state
    
    hsv = cv2.cvtColor(frame, cv2.COLOR_RGB2HSV)
    roi = hsv[PARKING_ROI_TOP:, :]
    
    m1 = cv2.inRange(roi, np.array(PARKING_HSV_LOW1, dtype=np.uint8),
                          np.array(PARKING_HSV_HIGH1, dtype=np.uint8))
    m2 = cv2.inRange(roi, np.array(PARKING_HSV_LOW2, dtype=np.uint8),
                          np.array(PARKING_HSV_HIGH2, dtype=np.uint8))
    red_mask = cv2.bitwise_or(m1, m2)
    
    cnts, _ = cv2.findContours(red_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    best_cx = None
    best_area = 0.0
    for c in cnts:
        area = cv2.contourArea(c)
        if area > best_area:
            best_area = area
            M = cv2.moments(c)
            if M['m00'] > 0:
                best_cx = int(M['m10'] / M['m00'])
    
    if best_area < PARKING_MIN_AREA or best_cx is None:
        l, r = controller.compute(error or 0)
        scale = PARKING_SPEED / max(abs(l), abs(r), 1)
        motor.set_speed(*_apply_dir(l * scale, r * scale))
        return
    
    off = best_cx - (WIDTH // 2)
    if abs(off) <= PARKING_CENTER_TOL and best_area > PARKING_MIN_AREA * 4:
        motor.brake()
        _state = 'PARK_TAMAM'
        return
    
    steer = float(off) * 0.3
    l = PARKING_SPEED + steer
    r = PARKING_SPEED - steer
    motor.set_speed(*_apply_dir(l, r))


# ---------------------------------------------------------------------------
# Sürüş döngüsü (ana mantık)
# ---------------------------------------------------------------------------
def drive_loop() -> None:
    global _running, _state, _state_timer, _ovt_phase, _manual_green, _lane_lost_time
    global _race_start_time, _finish_printed, _time_warning_printed, _no_overtake_until
    global _learn_mode, _replay_mode, _wall_fc, _seg_timer

    frame_count = 0
    last_print  = time.time()
    _prev_t     = time.time()
    _recorder: _RouteRecorder | None = None
    _player:   _RoutePlayer   | None = None

    _err_count = 0

    while _running:
      try:
        now   = time.time()
        dt    = now - _prev_t
        _prev_t = now

        frame = camera.capture()
        error, debug = lane_detector.process(frame)
        events = event_detector.detect(frame)
        light = events['traffic_light']
        _err_count = 0

        # Duvar kontrolü (her 2 kareden biri)
        _wall_fc += 1
        wall_override: int | None = None
        if _wall_fc % 2 == 0:
            wall_override = _check_wall(frame)

        # Kayıt / oynatma başlatma
        if _learn_mode and _recorder is None:
            _recorder = _RouteRecorder()
            print("[route] Yeni kayıt başladı")
        if not _learn_mode and _recorder is not None:
            _recorder.save()
            _recorder = None
        if _replay_mode and _player is None:
            try:
                _player = _RoutePlayer()
            except FileNotFoundError:
                print("[route] route.json bulunamadı — önce L ile kayıt yapın")
                _replay_mode = False
        if not _replay_mode and _player is not None:
            _player = None


        # Yarış zaman uyarısı (Kural 4.4)
        if (_race_start_time is not None
                and not _time_warning_printed
                and now - _race_start_time > RACE_TIME_LIMIT_SEC):
            _time_warning_printed = True
            print(f"[main] ⚠  {RACE_TIME_LIMIT_SEC:.0f} sn DOLDU — hakem turu sonlandirabilir!")

        # ================================================================
        # Durum makinesi
        # ================================================================
        if _state == 'BEKLIYOR':
            motor.brake()
            if light == 'green':
                _state = 'SURUYOR'
                controller.reset()
                if _race_start_time is None:
                    _race_start_time = now
                if _segment_mode:
                    _seg_timer = now   # bekleme süresini gormezden gel
                    print("[seg] Segment timer yeşil ışıkla resetlendi")
                print("[main] 🚦 YEŞİL IŞIK ALGILANDI — HAREKET! (Kural 3.4.1)")

        elif _state == 'SURUYOR':
            sign = events.get('sign_type')

            # Tabela tepkileri — yol tespitinden önce kontrol edilir
            if sign == 'cikmazsokak':
                _state = 'CIKMAZSOKAK'
                motor.brake()
                print("[main] 🚫 ÇIKMAZ SOKAK tabelası — araç durdu")
            elif sign == 'sollamabam':
                _no_overtake_until = now + _NO_OVERTAKE_SEC
                print(f"[main] ⛔ SOLLAMA YASAĞI — {_NO_OVERTAKE_SEC:.0f}s geçerli")

            if events['crosswalk']:
                if events['crosswalk_close']:
                    _state = 'YAYA_GECİDİ'
                    _state_timer = now
                    motor.brake()
                else:
                    _state = 'YAYA_YAKLAS'
                    _state_timer = now
            elif events['hemzemin']:
                if events['hemzemin_close']:
                    _state = 'HEMZEMIN'
                    _state_timer = now
                    motor.brake()
                else:
                    _state = 'HEMZEMIN_YAKLAS'
                    _state_timer = now
            elif events['speed_bump']:
                _state = 'TUMSEK'
                _state_timer = now
            elif events['orange_car'] and not events['yellow_car'] and now >= _no_overtake_until:
                _state = 'SOLLAMA'
                _state_timer = now
                _ovt_phase = 0
            elif events['parking_zone']:
                _state = 'PARK'
                controller.reset()
            else:
                # ── Segment sürüş modu ───────────────────────────────────
                if _segment_mode:
                    _run_segment_drive(now, frame)
                    # Wall override sadece uzun düzlüklerde (0,2,4,6) —
                    # dönüşler ve park manevrası (1,3,5,7-12) korunur
                    if wall_override is not None and _seg_phase in (0, 2, 4, 6):
                        l = STRAIGHT_SPEED + wall_override
                        r = STRAIGHT_SPEED - wall_override
                        motor.set_speed(*_apply_dir(l, r))

                # ── Oynatma / şerit modu (segment kapalıysa) ─────────────
                elif _replay_mode and _player is not None:
                    cmd = _player.step(dt)
                    if cmd is None:
                        print("[route] Oynatma bitti — normal sürüşe dönüldü")
                        _replay_mode = False
                        _player = None
                    else:
                        l, r = cmd
                        if wall_override is not None:
                            # Duvar görüldü → override steering
                            l = BASE_SPEED + wall_override
                            r = BASE_SPEED - wall_override
                            print(f"[route] DUVAR kaçınma: steer={wall_override:+d}")
                        motor.set_speed(*_apply_dir(l, r))

                # ── Normal şerit takibi ───────────────────────────────────
                elif error is None:
                    if wall_override is not None:
                        l = BASE_SPEED + wall_override
                        r = BASE_SPEED - wall_override
                        motor.set_speed(*_apply_dir(l, r))
                    else:
                        if _lane_lost_time is None:
                            _lane_lost_time = now
                            print("[main] ⚠  SERIT KAYIP — sola donus basladi")
                        lost_sec = now - _lane_lost_time
                        if lost_sec < LANE_LOST_TURN_SEC:
                            bias = (LANE_LOST_TURN_BIAS
                                    if controller.prev_error >= 0
                                    else -LANE_LOST_TURN_BIAS)
                            l, r = controller.compute(bias)
                            motor.set_speed(*_apply_dir(l, r))
                        else:
                            motor.brake()
                else:
                    global _lane_corr_until, _lane_corr_dir
                    if _lane_lost_time is not None:
                        print("[main] OK serit tekrar bulundu")
                        _lane_lost_time = None
                        controller.reset()

                    # ── Öncelik: Wall > Lane correction > PD ───────────
                    left_ok, right_ok = lane_detector.lane_presence()
                    if wall_override is not None:
                        # Güvenlik: duvar tehdidi her zaman öncelik
                        motor.set_speed(*_apply_dir(BASE_SPEED + wall_override,
                                                    BASE_SPEED - wall_override))
                    elif now < _lane_corr_until:
                        c = _lane_corr_dir * LANE_CORRECT_BIAS
                        motor.set_speed(*_apply_dir(BASE_SPEED + c,
                                                    BASE_SPEED - c))
                    elif not right_ok and left_ok:
                        _lane_corr_until = now + LANE_CORRECT_SEC
                        _lane_corr_dir   = +1
                        print("[corr] Sağ şerit kayıp → sağa dön")
                    elif not left_ok and right_ok:
                        _lane_corr_until = now + LANE_CORRECT_SEC
                        _lane_corr_dir   = -1
                        print("[corr] Sol şerit kayıp → sola dön")
                    else:
                        l, r = controller.compute(error)
                        motor.set_speed(*_apply_dir(l, r))
                        if _learn_mode and _recorder is not None:
                            _recorder.record(now, l, r)

        elif _state == 'YAYA_YAKLAS':
            # Yaya geçidini gördük, henüz 30 cm eşiğine gelmedik — yavaş yaklaş.
            timeout = (now - _state_timer) >= APPROACH_TIMEOUT_SEC
            if events['crosswalk_close'] or timeout:
                _state = 'YAYA_GECİDİ'
                _state_timer = now
                motor.brake()
            elif error is None:
                motor.brake()
            else:
                l, r = controller.compute(error)
                scale = APPROACH_SPEED / max(abs(l), abs(r), 1)
                motor.set_speed(*_apply_dir(l * scale, r * scale))

        elif _state == 'HEMZEMIN_YAKLAS':
            timeout = (now - _state_timer) >= APPROACH_TIMEOUT_SEC
            if events['hemzemin_close'] or timeout:
                _state = 'HEMZEMIN'
                _state_timer = now
                motor.brake()
            elif error is None:
                motor.brake()
            else:
                l, r = controller.compute(error)
                scale = APPROACH_SPEED / max(abs(l), abs(r), 1)
                motor.set_speed(*_apply_dir(l * scale, r * scale))

        elif _state == 'YAYA_GECİDİ':
            motor.brake()
            if now - _state_timer >= CROSSWALK_WAIT_SEC:
                _state = 'SURUYOR'
                controller.reset()

        elif _state == 'HEMZEMIN':
            motor.brake()
            if now - _state_timer >= HEMZEMIN_WAIT_SEC:
                _state = 'SURUYOR'
                controller.reset()

        elif _state == 'TUMSEK':
            l, r = controller.compute(error or 0)
            scale = SPEED_BUMP_SPEED / max(abs(l), abs(r), 1)
            motor.set_speed(*_apply_dir(l * scale, r * scale))
            if now - _state_timer >= SPEED_BUMP_SLOW_SEC:
                _state = 'SURUYOR'

        elif _state == 'SOLLAMA':
            _run_overtaking(error, now)

        elif _state == 'PARK':
            _run_parking(frame, error)

        elif _state == 'CIKMAZSOKAK':
            motor.brake()

        elif _state == 'PARK_TAMAM':
            motor.brake()
            if not _finish_printed:
                _finish_printed = True
                if _race_start_time is not None:
                    elapsed = now - _race_start_time
                    bonus = 240.0 - elapsed
                    print(f"[main] 🏁 BITIRME: {elapsed:.1f}s | "
                          f"Bitirme katsayisi: {bonus:+.0f} (Kural 4.3)")
        
        # ---- Kayıt ----
        logger.update(error)

        # ---- Önizleme penceresi ----
        if SHOW_PREVIEW:
            raw_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            cv2.putText(raw_bgr,
                        f"{_state} | {f'{error:+d}px' if error is not None else 'SERIT YOK'}",
                        (8, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 255), 2)
            debug_bgr = cv2.cvtColor(debug, cv2.COLOR_RGB2BGR)
            debug_bgr = cv2.resize(debug_bgr, (WIDTH, debug_bgr.shape[0]))
            cv2.imshow('Otonom Arac', np.vstack([raw_bgr, debug_bgr]))
            if cv2.waitKey(1) & 0xFF == ord('q'):
                _running = False

        # ---- Periyodik bilgi ----
        frame_count += 1
        if now - last_print >= STATUS_PRINT_INTERVAL:
            err_str   = f"{error:+d}px" if error is not None else "SERIT_YOK"
            light_str = light or "yok"
            fps       = frame_count / (now - last_print)
            ev_flags  = " ".join(
                k.upper() for k, v in events.items()
                if v and k not in ('traffic_light', 'sign_type', 'sign_blue')
            ) or "-"
            if events.get('sign_type'):
                ev_flags += f" TABELA:{events['sign_type']}"
            t_str = (f"t={now - _race_start_time:.0f}s "
                     if _race_start_time is not None else "")

            # Aktif mod bayrakları
            mode_flags = []
            if _segment_mode:
                mode_flags.append(
                    f"SEG[{_seg_phase}:{_SEG_PHASE_NAMES.get(_seg_phase, '?')}]"
                )
            if _learn_mode:   mode_flags.append("LRN")
            if _replay_mode:  mode_flags.append("RPL")
            mode_str = " ".join(mode_flags) or "-"

            # Şerit varlığı
            l_ok, r_ok = lane_detector.lane_presence()
            lane_str   = f"{'L' if l_ok else '-'}{'R' if r_ok else '-'}"

            print(f"[main] [{_state:14s}] {t_str}err={err_str:8s} | "
                  f"isik={light_str:5s} | mod={mode_str:18s} | serit={lane_str} | "
                  f"olaylar={ev_flags} | FPS={fps:.1f}")
            frame_count = 0
            last_print  = now

        _err_count = 0   # başarılı kare — hata sayıcısını sıfırla

      except Exception as _e:
        _err_count += 1
        import traceback
        print(f"[main] KARE HATASI ({_err_count}): {_e}")
        if _err_count == 1:
            traceback.print_exc()
        if _err_count > MAX_CONSECUTIVE_ERRORS:
            print(f"[main] Art arda {MAX_CONSECUTIVE_ERRORS}+ hata — çıkılıyor.")
            _running = False


# ---------------------------------------------------------------------------
# Kapatma
# ---------------------------------------------------------------------------
def _shutdown(sig=None, frame=None) -> None:
    global _running
    print("\n[main] Kapatılıyor...")
    _running = False
    try:
        motor.stop()
        camera.stop()
        logger.close()
        cv2.destroyAllWindows()
    except Exception as e:
        print(f"[main] Kapatma hatası: {e}")
    sys.exit(0)


signal.signal(signal.SIGINT,  _shutdown)
signal.signal(signal.SIGTERM, _shutdown)


# ---------------------------------------------------------------------------
# Giriş noktası
# ---------------------------------------------------------------------------
if __name__ == '__main__':
    # Headless tespiti — TTY yoksa systemd/servis modunda çalışıyoruz
    _is_headless = not sys.stdin.isatty()

    if _is_headless:
        print("[main] HEADLESS mod — terminal yok, otomatik konfigürasyon")
        # Headless'ta önizleme zorunlu kapalı
        SHOW_PREVIEW = False

        _mode = (HEADLESS_AUTO_MODE or 'none').lower()
        if _mode == 'replay':
            _route_path = os.path.join(os.path.dirname(__file__), ROUTE_FILE)
            if os.path.exists(_route_path):
                _replay_mode = True
                print(f"[main] Otomatik OYNATMA modu — {ROUTE_FILE} yüklenecek")
            else:
                print(f"[main] {ROUTE_FILE} bulunamadı → SEGMENT moduna düşülüyor")
                _segment_mode = True
                _seg_timer    = time.time()
        elif _mode == 'segment':
            _segment_mode = True
            _seg_timer    = time.time()
            print("[seg] Otomatik SEGMENT modu aktif — yeşil ışık bekleniyor")
        else:
            print("[main] Otomatik mod kapalı — buton/komut bekleniyor")
    else:
        # Etkileşimli mod — yardımı ve klavyeyi aç
        _print_help()
        kb_thread = threading.Thread(target=keyboard_listener, daemon=True)
        kb_thread.start()

    # Dosya tabanlı komut dinleyici — her zaman aktif (SSH ile uzaktan kontrol)
    cmd_thread = threading.Thread(target=file_command_listener, daemon=True)
    cmd_thread.start()


    print("[main] Kamera, lane detector, event detector hazır.")
    if _is_headless:
        print("[main] ✅ HEADLESS — yer yansıması yeşil ışık bekleniyor")
    else:
        print("[main] Ayar için: python tune.py / hsv_tune.py / pd_tune.py / calibrate.py")
        print("[main] ✅ Sistem hazır — YEŞİL IŞIK BEKLENİYOR...")
    print()

    # Ana sürüş döngüsü
    try:
        drive_loop()
    except KeyboardInterrupt:
        pass
    except Exception as e:
        import traceback
        print(f"[main] FATAL HATA: {e}")
        traceback.print_exc()
    finally:
        _shutdown()
