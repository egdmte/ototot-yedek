#!/usr/bin/env python3
# =============================================================================
# hsv_tune.py  —  HSV aralığı ayarlama aracı (GELİŞTİRİLMİŞ)
#
# Canlı kamera görüntüsünde bir rengi (beyaz şerit, kırmızı/yeşil ışık,
# turuncu araç, vb.) izole etmek için doğru HSV aralığını bulur.
# Slider'ları hareket ettir → maske önizlemesini gör → değerleri kopyala.
#
# Özellikler:
#   - 6 HSV slider + CLAHE slider
#   - V_mean otomatik gösterimi + profil önerisi
#   - Kuş bakışı (bird's-eye) önizleme
#   - 'p' ile profil geçişi (beyaz, kırmızı, yeşil, turuncu ...)
#   - 'd' ile DARK, 'n' ile NORMAL, 'b' ile BRIGHT profil hızlı yükle
#   - 'w' ile mevcut değerleri config.py'ye yaz
#   - 's' ile kaydet, 'q' ile çık
#
# Kullanım:
#   python hsv_tune.py
# =============================================================================
import cv2
import numpy as np
import time
import re
import os

try:
    from picamera2 import Picamera2
    _USE_PI = True
except ImportError:
    _USE_PI = False

from config import (
    WIDTH, HEIGHT, ROI_TOP_RATIO, PERSP_SRC,
    WHITE_HSV_LOW_DARK, WHITE_HSV_HIGH_DARK,
    WHITE_HSV_LOW_NORMAL, WHITE_HSV_HIGH_NORMAL,
    WHITE_HSV_LOW_BRIGHT, WHITE_HSV_HIGH_BRIGHT,
    CLAHE_CLIP_LIMIT, CLAHE_TILE_SIZE,
    GREEN_HSV_LOW, GREEN_HSV_HIGH,
    ORANGE_HSV_LOW, ORANGE_HSV_HIGH,
    YELLOW_HSV_LOW, YELLOW_HSV_HIGH,
    PARKING_HSV_LOW1, PARKING_HSV_HIGH1,
    PARKING_HSV_LOW2, PARKING_HSV_HIGH2,
)

# Sabit renk tanımları — çoklu maske modunda kullanılır
_COLOR_DEFS = [
    # (isim, low, high, BGR overlay rengi)
    ("Beyaz Serit",  WHITE_HSV_LOW_NORMAL, WHITE_HSV_HIGH_NORMAL, (255, 255, 255)),
    ("Yesil Isik",   GREEN_HSV_LOW,        GREEN_HSV_HIGH,        (0,   255,   0)),
    ("Turuncu Arac", ORANGE_HSV_LOW,       ORANGE_HSV_HIGH,       (0,   140, 255)),
    ("Sari Arac",    YELLOW_HSV_LOW,       YELLOW_HSV_HIGH,       (0,   230, 255)),
    ("Kirmizi Park", PARKING_HSV_LOW1,     PARKING_HSV_HIGH1,     (0,     0, 255)),
    ("Kirmizi Park2",PARKING_HSV_LOW2,     PARKING_HSV_HIGH2,     (0,     0, 200)),
]


def nothing(_): pass


# Kuş bakışı dönüşüm matrisi
_bird_h = int(HEIGHT * (1.0 - ROI_TOP_RATIO))
_bird_w = WIDTH
_M_bird = cv2.getPerspectiveTransform(
    np.float32(PERSP_SRC),
    np.float32([[0, 0], [_bird_w, 0], [0, _bird_h], [_bird_w, _bird_h]])
)


def _write_to_config(profile: str, low: tuple, high: tuple):
    """config.py dosyasında ilgili HSV satırlarını günceller."""
    cfg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.py")
    with open(cfg_path, "r", encoding="utf-8") as f:
        text = f.read()

    tag = profile.upper()  # DARK / NORMAL / BRIGHT
    pat_low  = re.compile(r"(WHITE_HSV_LOW_"  + tag + r"\s*=\s*)\(.*?\)")
    pat_high = re.compile(r"(WHITE_HSV_HIGH_" + tag + r"\s*=\s*)\(.*?\)")

    new_low  = f"({low[0]},   {low[1]},  {low[2]})"
    new_high = f"({high[0]}, {high[1]}, {high[2]})"

    text = pat_low.sub(  r"\g<1>" + new_low,  text)
    text = pat_high.sub( r"\g<1>" + new_high, text)

    with open(cfg_path, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"  ✅ config.py güncellendi: WHITE_HSV_*_{tag}")


def main():
    # Kamera başlat
    if _USE_PI:
        cam = Picamera2()
        cam.configure(cam.create_preview_configuration(
            main={"size": (WIDTH, HEIGHT), "format": "RGB888"}
        ))
        cam.start()
        time.sleep(2)
    else:
        cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH,  WIDTH)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)

    # Slider penceresi
    cv2.namedWindow("HSV Ayar")
    cv2.createTrackbar("H Min",  "HSV Ayar",   0,  180, nothing)
    cv2.createTrackbar("H Max",  "HSV Ayar", 180,  180, nothing)
    cv2.createTrackbar("S Min",  "HSV Ayar",   0,  255, nothing)
    cv2.createTrackbar("S Max",  "HSV Ayar", 255,  255, nothing)
    cv2.createTrackbar("V Min",  "HSV Ayar",   0,  255, nothing)
    cv2.createTrackbar("V Max",  "HSV Ayar", 255,  255, nothing)
    cv2.createTrackbar("CLAHE",  "HSV Ayar",  25,  100, nothing)  # ×0.1 → 0.0–10.0

    # Ön ayarlı profiller — 'p' tuşuyla geç
    PROFILES = {
        "beyaz_DARK":     (*WHITE_HSV_LOW_DARK,   *WHITE_HSV_HIGH_DARK),
        "beyaz_NORMAL":   (*WHITE_HSV_LOW_NORMAL, *WHITE_HSV_HIGH_NORMAL),
        "beyaz_BRIGHT":   (*WHITE_HSV_LOW_BRIGHT, *WHITE_HSV_HIGH_BRIGHT),
        "kirmizi_isik1":  (0, 120,   80,  10, 255, 255),
        "kirmizi_isik2":  (160, 120, 80, 180, 255, 255),
        "yesil_isik":     (40,  80,  60,  90, 255, 255),
        "turuncu_arac":   (5,  140,  80,  25, 255, 255),
        "sifirla":        (0,    0,   0, 180, 255, 255),
    }
    profile_keys = list(PROFILES.keys())
    profile_idx  = 0

    def apply_profile(name):
        h1, s1, v1, h2, s2, v2 = PROFILES[name]
        cv2.setTrackbarPos("H Min",  "HSV Ayar", h1)
        cv2.setTrackbarPos("H Max",  "HSV Ayar", h2)
        cv2.setTrackbarPos("S Min",  "HSV Ayar", s1)
        cv2.setTrackbarPos("S Max",  "HSV Ayar", s2)
        cv2.setTrackbarPos("V Min",  "HSV Ayar", v1)
        cv2.setTrackbarPos("V Max",  "HSV Ayar", v2)
        print(f"[Profil] {name} yüklendi")

    # CLAHE slider'ını mevcut değere ayarla
    cv2.setTrackbarPos("CLAHE", "HSV Ayar", int(CLAHE_CLIP_LIMIT * 10))

    print("="*55)
    print("  HSV AYAR ARACI — GELİŞTİRİLMİŞ")
    print("="*55)
    print("Kontroller:")
    print("  'p' → sonraki ön ayar profili")
    print("  'd' → DARK profili hızlı yükle")
    print("  'n' → NORMAL profili hızlı yükle")
    print("  'b' → BRIGHT profili hızlı yükle")
    print("  'm' → ÇOKLU MASKE modu (tüm renkler aynı anda)")
    print("  's' → mevcut değerleri kaydet (listeye)")
    print("  'w' → mevcut değerleri config.py'ye YAZ")
    print("  'q' → çık")
    print(f"\nMevcut profil: {profile_keys[profile_idx]}")

    saved: list = []
    cur_profile_name = profile_keys[profile_idx]
    multi_mask_mode = False

    try:
        while True:
            # Kare al
            if _USE_PI:
                frame_rgb = cam.capture_array()
                frame = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)
            else:
                ret, frame = cap.read()
                if not ret:
                    continue
                frame = cv2.resize(frame, (WIDTH, HEIGHT))

            # CLAHE uygula
            clahe_val = cv2.getTrackbarPos("CLAHE", "HSV Ayar") / 10.0
            if clahe_val > 0.1:
                lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
                cl = cv2.createCLAHE(clipLimit=clahe_val,
                                     tileGridSize=CLAHE_TILE_SIZE)
                lab[:, :, 0] = cl.apply(lab[:, :, 0])
                frame_eq = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
            else:
                frame_eq = frame

            hsv = cv2.cvtColor(frame_eq, cv2.COLOR_BGR2HSV)

            # V_mean hesapla
            v_mean = float(hsv[:, :, 2].mean())
            if v_mean < 100:
                auto_profile = "DARK"
            elif v_mean > 200:
                auto_profile = "BRIGHT"
            else:
                auto_profile = "NORMAL"

            # Slider değerleri oku
            h_lo = cv2.getTrackbarPos("H Min", "HSV Ayar")
            h_hi = cv2.getTrackbarPos("H Max", "HSV Ayar")
            s_lo = cv2.getTrackbarPos("S Min", "HSV Ayar")
            s_hi = cv2.getTrackbarPos("S Max", "HSV Ayar")
            v_lo = cv2.getTrackbarPos("V Min", "HSV Ayar")
            v_hi = cv2.getTrackbarPos("V Max", "HSV Ayar")

            lower = np.array([h_lo, s_lo, v_lo], dtype=np.uint8)
            upper = np.array([h_hi, s_hi, v_hi], dtype=np.uint8)
            mask  = cv2.inRange(hsv, lower, upper)

            # Kuş bakışı görünüm
            roi = frame_eq[int(HEIGHT * ROI_TOP_RATIO):, :]
            bird = cv2.warpPerspective(roi, _M_bird, (_bird_w, _bird_h))
            bird_hsv  = cv2.cvtColor(bird, cv2.COLOR_BGR2HSV)
            bird_mask = cv2.inRange(bird_hsv, lower, upper)

            hw, hh = WIDTH // 2, HEIGHT // 2

            if multi_mask_mode:
                # ── ÇOKLU MASKE MODU ──────────────────────────────
                # Her renk için maske oluştur, renkli overlay olarak birleştir
                overlay = frame_eq.copy()
                legend_y = 22
                for name_c, lo_c, hi_c, bgr_c in _COLOR_DEFS:
                    lo_arr = np.array(lo_c, dtype=np.uint8)
                    hi_arr = np.array(hi_c, dtype=np.uint8)
                    m = cv2.inRange(hsv, lo_arr, hi_arr)
                    px = int(m.sum() / 255)
                    # Renkli overlay
                    color_layer = np.zeros_like(frame_eq)
                    color_layer[:] = bgr_c
                    overlay[m > 0] = cv2.addWeighted(
                        overlay, 0.4, color_layer, 0.6, 0
                    )[m > 0]
                    # Etiket
                    cv2.putText(overlay, f"{name_c}: {px}px",
                                (5, legend_y), cv2.FONT_HERSHEY_SIMPLEX,
                                0.45, bgr_c, 2)
                    legend_y += 20

                cv2.putText(overlay, f"V_mean:{v_mean:.0f} => {auto_profile}  CLAHE:{clahe_val:.1f}",
                            (5, legend_y + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 200, 255), 2)
                cv2.putText(overlay, "[m] Tekli moda don",
                            (5, legend_y + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (180, 180, 180), 1)

                # Kuş bakışında da çoklu maske
                bird_overlay = bird.copy()
                for name_c, lo_c, hi_c, bgr_c in _COLOR_DEFS:
                    lo_arr = np.array(lo_c, dtype=np.uint8)
                    hi_arr = np.array(hi_c, dtype=np.uint8)
                    bm = cv2.inRange(bird_hsv, lo_arr, hi_arr)
                    cl = np.zeros_like(bird)
                    cl[:] = bgr_c
                    bird_overlay[bm > 0] = cv2.addWeighted(
                        bird_overlay, 0.4, cl, 0.6, 0
                    )[bm > 0]

                display = np.hstack([
                    cv2.resize(overlay,      (hw, hh)),
                    cv2.resize(bird_overlay, (hw, hh)),
                ])
                cv2.imshow("HSV Ayar", display)

            else:
                # ── TEKLİ MASKE MODU (slider) ─────────────────────
                colored_mask = cv2.bitwise_and(frame_eq, frame_eq, mask=mask)
                mask_bgr     = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
                bird_bgr     = cv2.cvtColor(bird_mask, cv2.COLOR_GRAY2BGR)

                px_count = int(mask.sum() / 255)
                bird_px  = int(bird_mask.sum() / 255)

                info_frame = frame.copy()
                cv2.putText(info_frame, f"H:{h_lo}-{h_hi} S:{s_lo}-{s_hi} V:{v_lo}-{v_hi}",
                            (5, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 230, 230), 2)
                cv2.putText(info_frame, f"V_mean:{v_mean:.0f} => {auto_profile}",
                            (5, 44), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 200, 255), 2)
                cv2.putText(info_frame, f"CLAHE:{clahe_val:.1f}  Piksel:{px_count}",
                            (5, 66), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
                cv2.putText(info_frame, f"Profil: {cur_profile_name}",
                            (5, 88), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 180, 0), 2)

                cv2.putText(bird_bgr, f"Bird px:{bird_px}",
                            (5, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 0), 1)

                bh_resized = cv2.resize(bird_bgr, (hw, hh))

                display = np.hstack([
                    cv2.resize(info_frame,    (hw, hh)),
                    cv2.resize(mask_bgr,      (hw, hh)),
                ])
                display2 = np.hstack([
                    cv2.resize(colored_mask,  (hw, hh)),
                    bh_resized,
                ])
                cv2.imshow("HSV Ayar", np.vstack([display, display2]))

            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('p'):
                profile_idx = (profile_idx + 1) % len(profile_keys)
                cur_profile_name = profile_keys[profile_idx]
                apply_profile(cur_profile_name)
            elif key == ord('d'):
                cur_profile_name = "beyaz_DARK"
                apply_profile(cur_profile_name)
            elif key == ord('n'):
                cur_profile_name = "beyaz_NORMAL"
                apply_profile(cur_profile_name)
            elif key == ord('b'):
                cur_profile_name = "beyaz_BRIGHT"
                apply_profile(cur_profile_name)
            elif key == ord('m'):
                multi_mask_mode = not multi_mask_mode
                mode_str = "ÇOKLU MASKE" if multi_mask_mode else "TEKLİ (slider)"
                print(f"[Mod] {mode_str}")
            elif key == ord('w'):
                # config.py'ye yaz
                lo_tuple = (h_lo, s_lo, v_lo)
                hi_tuple = (h_hi, s_hi, v_hi)
                if "DARK" in cur_profile_name.upper():
                    _write_to_config("DARK", lo_tuple, hi_tuple)
                elif "BRIGHT" in cur_profile_name.upper():
                    _write_to_config("BRIGHT", lo_tuple, hi_tuple)
                else:
                    _write_to_config("NORMAL", lo_tuple, hi_tuple)
                print(f"  → ({lo_tuple}) → ({hi_tuple})")
            elif key == ord('s'):
                entry = {
                    "isim": cur_profile_name,
                    "alt": (h_lo, s_lo, v_lo),
                    "ust": (h_hi, s_hi, v_hi),
                }
                saved.append(entry)
                print(f"[Kaydedildi] ({h_lo},{s_lo},{v_lo}) → ({h_hi},{s_hi},{v_hi})")

    finally:
        if _USE_PI:
            cam.stop()
        else:
            cap.release()
        cv2.destroyAllWindows()

    # Sonuçları yazdır
    print("\n" + "="*55)
    print("  KAYDEDİLEN HSV ARALIKLARINI config.py'YE YAPISTIR:")
    print("="*55)
    for s in saved:
        print(f"\n# {s['isim']}")
        print(f"  ALT  = {s['alt']}")
        print(f"  ÜST  = {s['ust']}")

    if not saved:
        print(f"\nSon değerler (kaydetmedin ama bunları kullanabilirsin):")
        print(f"  ALT  = ({h_lo}, {s_lo}, {v_lo})")
        print(f"  ÜST  = ({h_hi}, {s_hi}, {v_hi})")
    print(f"\n  CLAHE = {cv2.getTrackbarPos('CLAHE', 'HSV Ayar') / 10.0:.1f}")


if __name__ == "__main__":
    main()
