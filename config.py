# =============================================================================
# config.py  —  Tüm ayarlanabilir parametreler tek yerden
#
# Yarış günü önce calibrate.py, sonra camera.py çalıştır,
# değerleri buraya yapıştır, sistemi başlat.
# =============================================================================

# ---------------------------------------------------------------------------
# Kamera çözünürlüğü
# ---------------------------------------------------------------------------
WIDTH  = 800
HEIGHT = 680

# ---------------------------------------------------------------------------
# Perspektif / ROI
# ---------------------------------------------------------------------------
# Görüntünün alttan itibaren kaçta kaçını kullanalım (0.55 → üst %45 atılır).
ROI_TOP_RATIO = 0.55

# Perspektif dörtgeni — TAM KARE piksel koordinatları.
# Sıra: sol-üst, sağ-üst, sol-alt, sağ-alt
# Gerçek pistinize göre calibrate.py ile ayarlayın.
# ⚠️  800×680 çözünürlük için yeniden kalibre edilmeli (calibrate.py çalıştırın).
PERSP_SRC = [[174, 126], [564, 125], [0, 315], [783, 290]]# sol-üst, sağ-üst, sol-alt, sağ-alt

# ---------------------------------------------------------------------------
# Şerit tespiti
# ---------------------------------------------------------------------------
# Histogramda minimum sütun toplamı — şerit tepe noktası geçerliliği için.
MIN_LANE_SIGNAL = 200

# Şerit Kalitesi Kontrolü: Histogram tepe noktası sinyal güvenliği
MIN_LANE_SIGNAL_QUALITY_RATIO = 1.0  # max(hist) < MIN_LANE_SIGNAL * ratio ise red et

# Yalnızca bir şerit görünüyorken kullanılan varsayılan şerit genişliği (px).
# Gerçek pistinizde camera.py ile ölçün.
ASSUMED_LANE_WIDTH = 300

# Beyaz şerit için HSV aralığı.
# camera.py'de tesis ışığı altında doğrulayın.
# ADAPTIF HSV: Parlaklık ortalamasına göre dinamik ayarlama
WHITE_HSV_LOW  = (0,   0,   85)   # pist ölçümü: V_min=97 → 85 (marjlı)
WHITE_HSV_HIGH = (180, 85, 255)   # pist ölçümü: S_max=77 → 85 (marjlı)

# Adaptif HSV profilleri (V_mean'e göre otomatik seçim)
# Karanlık: V_mean < 100
WHITE_HSV_LOW_DARK   = (0,   0,  70)
WHITE_HSV_HIGH_DARK  = (180, 100, 255)

# Normal: 100 <= V_mean <= 200
WHITE_HSV_LOW_NORMAL  = (0,   0,  80)
WHITE_HSV_HIGH_NORMAL = (180, 100, 255)

# Parlak: V_mean > 200
WHITE_HSV_LOW_BRIGHT  = (0,   0,  120)
WHITE_HSV_HIGH_BRIGHT = (180, 55, 235)  # V_max=235: spektral yansımaları (V≈255) dışarıda bırakır

# Şerit sinyali MIN_LANE_SIGNAL'ın altına düştükten sonra kaç kare güvenilir.
LANE_MEMORY_FRAMES = 25

# Son bilinen konumdan kaç piksel içinde arama yapılır.
LANE_SEARCH_WINDOW = 120

# ---------------------------------------------------------------------------
# PD denetleyici — OPTIMIZE EDİLMİŞ
# ---------------------------------------------------------------------------
KP = 0.30   # oransal kazanç
KD = 0.45   # türevsel kazanç

# İntegral kazancı + anti-windup
# Sürekli virajda PD'nin sıfırlayamadığı kalıcı hatayı kapatır.
# INTEGRAL_MAX küçük tutulur ki dış-yörüngeye sürüklenmeyi düzeltsin ama
# uzun düz hatlarda biriken bias'la salınıma yol açmasın.
KI           = 0.04
INTEGRAL_MAX = 50.0

# Büyük hatalar için dinamik kazanç artışı (|error| > 30 iken etkin)
KP_LARGE_ERROR_MULT = 1.3  # oransal kazanç çarpanı
KD_LARGE_ERROR_MULT = 1.2  # türevsel kazanç çarpanı

# Derivative cap (salınım önleme)
DERIV_CAP = 150

# Crossing (viraj) için KD artırma (|derivative| > 50 iken etkin)
CROSSING_KD_MULT = 1.2  # türevsel kazanç çarpanı

# ---------------------------------------------------------------------------
# Motor hızları (0–100 %) — OPTIMIZE EDİLMİŞ
# ---------------------------------------------------------------------------
BASE_SPEED = 58   # hata = 0 iken seyir hızı (%60 civarı — pil tasarrufu)
MIN_SPEED  = 25   # minimum hız (virajda durmama)
MAX_SPEED  = 62   # maksimum hız — %60'ta sabit tavan
K_SPEED    = 0.45 # hız = BASE - K_SPEED * |hata|

# Hız-Viraj Koordinasyonu: Derivative bazlı yavaşlama
DERIV_SLOWDOWN_THRESHOLD = 50   # |derivative| > 50 ise MIN_SPEED'e
DERIV_MEDIUM_THRESHOLD   = 30   # |derivative| > 30 ise BASE - 10

# Motor dengeleme katsayıları — mekanik dengesizliği giderir.
# Düşük hızda (< 40%) ve yüksek hızda (> 70%) ayrı profiller
LEFT_TRIM_LOW   = 1.0   # < 40% hızda sol trim
LEFT_TRIM_HIGH  = 1.0   # > 70% hızda sol trim
RIGHT_TRIM_LOW  = 1.0   # < 40% hızda sağ trim
RIGHT_TRIM_HIGH = 1.0   # > 70% hızda sağ trim

# Ölü bölge telafisi (20% ölü bölge)
DEAD_ZONE_PERCENT = 20   # PWM sinyalinin üst % kaçı ölü bölge
DEAD_ZONE_MIN_PWM = 30   # Ölü bölgeyi aşan minimum PWM

# ---------------------------------------------------------------------------
# GPIO pinleri (BCM numaralandırması)
# ---------------------------------------------------------------------------
RIGHT_IN1     = 17
RIGHT_IN2     = 27
LEFT_IN1      = 22
LEFT_IN2      = 23
LEFT_PWM_PIN  = 12
RIGHT_PWM_PIN = 13

# Fiziksel başlatma butonu (BCM).
# Yarışta bilgisayarsız başlatma → +50 puan bonusu.
START_BUTTON_PIN = 16

# ---------------------------------------------------------------------------
# Kamera renk sırası düzeltme
# ---------------------------------------------------------------------------
# Bazı Raspberry Pi / picamera2 donanım+sürüm kombinasyonlarında
# "RGB888" formatı talep edilmesine rağmen kare BGRA veya BGR sıralı gelebilir.
# Kameradan gelen görüntünün RENK KANALLARI TERS görünüyorsa (beyaz mavi gibi,
# turuncu mavi gibi) bu bayrağı True yapın.
CAMERA_BGR_OUTPUT  = True  # True → kamera BGR dönüyor, RGB'ye çevir
CAMERA_ROTATE_180  = True   # True → kamera 180° döndürülür (ters montaj)

# Sürüş sırasında önizleme penceresi (main.py). False = performans modu.
# Yarış: KAPALI (monitör yok). Dev: True yapılabilir.
SHOW_PREVIEW = False

# Headless (terminal yok) modda otomatik mod seçimi.
#   'replay'  → route.json yüklü ise oynat (eğitim verisi öncelikli)
#               yoksa SEGMENT moduna otomatik düşer (fallback)
#   'segment' → 12 fazlı sabit rota
#   'none'    → manuel; SSH ile veya komut dosyası ile tetiklenmesi gerekir
# Olay (yaya geçidi/hemzemin/tümsek) tespiti her durumda önceliklidir.
HEADLESS_AUTO_MODE = 'segment'

# Yarış günü dış komut dosyası — SSH ile faz değiştirme/iptal:
#   echo 6    > /tmp/otonom_cmd   # segment Faz 6'dan başlat
#   echo stop > /tmp/otonom_cmd   # segment iptal et
#   echo green> /tmp/otonom_cmd   # yeşil ışık simüle et
CMD_FILE = '/tmp/otonom_cmd'
CMD_POLL_SEC = 0.3   # dosyayı kaç saniyede bir kontrol et

# ---------------------------------------------------------------------------
# Kayıt
# ---------------------------------------------------------------------------
LOG_DURATION_SEC = 120
LOG_FILE         = "error_log.csv"

# ---------------------------------------------------------------------------
# Olay tespiti — ROI'lar
# ---------------------------------------------------------------------------
# Trafik ışığı / levha için üst ROI
SIGNAL_ROI_TOP    = 0
SIGNAL_ROI_BOTTOM = 200

# Yol yüzeyi olayları (yaya geçidi, hemzemin, tümsek) için alt ROI
ROAD_ROI_TOP    = 300
ROAD_ROI_BOTTOM = 680

# ---------------------------------------------------------------------------
# Trafik ışığı renkleri — HSV
# ---------------------------------------------------------------------------
# KIRMIZI: ton çift aralıklıdır (0-10 ve 160-180)
RED_HSV_LOW1  = (0,   120, 80)
RED_HSV_HIGH1 = (10,  255, 255)
RED_HSV_LOW2  = (160, 120, 80)
RED_HSV_HIGH2 = (180, 255, 255)

# YEŞİL
GREEN_HSV_LOW  = (40,  80, 60)
GREEN_HSV_HIGH = (90, 255, 255)

# Geçerli sinyal blobu için minimum kontur alanı (px²)
SIGNAL_MIN_AREA = 300

# Yer yansıması ile yeşil ışık tespiti — akan yazı / ekran false positive'lerini önler.
# Tavandaki ışık yere odaklı yeşil bir leke düşürür; akan yazı düşürmez.
GROUND_LIGHT_ROI_TOP    = 320   # yansıma aranacak üst sınır (px) — yol ROI içinde
GROUND_LIGHT_ROI_BOTTOM = 620   # yansıma aranacak alt sınır (px)
GROUND_LIGHT_MIN_AREA   = 500   # min yeşil yansıma alanı (px²)

# ---------------------------------------------------------------------------
# Yaya geçidi / hemzemin geçit tespiti
# ---------------------------------------------------------------------------
# Kaç adet yatay beyaz bant = yaya geçidi
# ⚠️ ÖNEMLİ: Düşük değer (2) düz yolu da yaya geçidi sanır!
# Gerçek yaya geçidinde 4-6 bant vardır.
CROSSWALK_MIN_STRIPES = 4

# Hemzemin X-deseni: her çapraz yönde en az kaç çizgi olmalı
HEMZEMIN_DIAG_MIN_LINES = 2

# ---------------------------------------------------------------------------
# Olay debounce
# ---------------------------------------------------------------------------
# Bir olay kaç ardışık karede görünmeli ki gerçek kabul edilsin
EVENT_DEBOUNCE_FRAMES = 6

# Olay "yakın" sayılması için road ROI'nun bu orandan sonraki alt diliminde
# desenin görünmesi gerekir (0.75 = ROI'nun alt %25'i = ~30 cm).
# Yaya geçidi ve hemzemin için "30 cm önce dur" kuralı (3.4.2, 3.4.4).
EVENT_NEAR_ROI_RATIO = 0.75

# ---------------------------------------------------------------------------
# Şerit kayıp failsafe
# ---------------------------------------------------------------------------
# Şerit algılanamadığında araç son dönüş yönünü korur (prev_error işaretinden).
# LANE_LOST_TURN_SEC saniye içinde şerit tekrar bulunmazsa araç durur.
LANE_LOST_TURN_SEC  = 3.5   # dönüş süresi (s) — arabaya göre ayarla
LANE_LOST_TURN_BIAS = 100   # şerit kayıpken kullanılan yapay hata büyüklüğü (px); yön prev_error'dan alınır

LANE_CORRECT_SEC    = 0.5   # tek taraf şerit kayıpken yön düzeltme süresi
LANE_CORRECT_BIAS   = 70    # düzeltme steering bias (px) — pistte ayarla

# ---------------------------------------------------------------------------
# Rota kayıt / oynatma  (L tuşu = kayıt, P tuşu = oynat)
# ---------------------------------------------------------------------------
ROUTE_FILE        = 'route.json'  # kayıt dosyası
WALL_WHITE_RATIO  = 0.40          # yarı-karenin bu oranı beyazsa duvar var
WALL_STEER_FORCE  = 90            # duvar kaçınma steering kuvveti (px sapma eşdeğeri)

# ---------------------------------------------------------------------------
# Pist segment süreleri — BASE_SPEED=58, ~70 cm/sn (ölçüldü: 50%→60cm/sn, 58%→69.6cm/sn)
# Gerçek değerleri pistte ölçüp güncelle.
# ---------------------------------------------------------------------------
#   Pist: dikey 10 m  ×  yatay 6 m  ×  genişlik 1 m
#   İki sağ dönüş — dönüş süreleri pistte ölçülecek
#
# Pist şekli (bir tur):
#
#   START
#   │
#   │  10 m düzlük  (SEG_LONG_SEC)
#   │
#   └─► sağ 90°  (SEG_TURN_RIGHT_SEC)
#        1 m düz  (SEG_CONNECTOR_SEC)
#       sağ 90°  (SEG_TURN_RIGHT_SEC)
#   │
#   │  10 m düzlük  (SEG_LONG_SEC)   ← U dönüşü sonrası ikinci uzun kol
#   │
#   └─► ... (diğer köşe — ölçülecek)
#
# Pist gerçek sırası: Düzlük 1 → Sağ U → Düzlük 2 → Sol U → Düzlük 4 → Sağ U → Düzlük 3 → PARK
#
STRAIGHT_SPEED         = 58    # tüm düz fazlarda sabit hız (%)

SEG_LONG_1_SEC         = 12.9  # Düzlük 1 — tam mesafe eksi 1 yol genişliği güvenlik (14.3-1.4)
SEG_LONG_SEC           = 14.3  # Düzlük 2 ve 4 (10 m / 0.70 ≈ 14.3 sn)
SEG_TURN_SEC           =  2.25 # Tüm U-dönüşler  (1000 mm genişlik, π×0.5/0.70)
SEG_CONNECTOR_SEC      =  0.6  # İki sağ U arası ~400 mm bağlantı  (0.4/0.70)
SEG_TURN_BIAS          = 80    # dönüş steering bias — pistte ayarla

# Park yaklaşım fazı (Düzlük 4 sonrası)
SEG_PARK_STRAIGHT_SEC  =  2.0  # 3× düz ilerleme süresi
SEG_PARK_STEER_SEC     =  0.5  # Sağa/sola kısa manevra — PİSTTE ÖLÇÜP DÜZELT
SEG_PARK_STEER_BIAS_R  = 60    # park sağa steer bias
SEG_PARK_STEER_BIAS_L  = -60   # park sola steer bias

# Renk marker tespiti (park alanı)
PARK_PLATE_MIN_AREA    = 500   # renk blob min alanı (px²)
PARK_PLATE_KP          = 0.25  # renk merkez takip kazancı
PARK_SPEED             = 38    # park hızı (%)

# ---------------------------------------------------------------------------
# Durum makinesi zamanlaması
# ---------------------------------------------------------------------------
CROSSWALK_WAIT_SEC  = 5.0   # yaya geçidinde bekleme (kural: ≥5 s)
HEMZEMIN_WAIT_SEC   = 5.0   # hemzemin geçitte bekleme (kural: ≥5 s)
SPEED_BUMP_SLOW_SEC = 1.5   # tümsek üzerinde yavaş geçiş süresi
SPEED_BUMP_SPEED    = 25    # tümsek geçişi sırasında hız (%)

# Yaklaşma hızı: yaya geçidi/hemzemin tespit edildi ama henüz yakın değil
# durumunda kullanılır. Şerit takibi açık kalır, sadece hız düşer.
APPROACH_SPEED       = 35
APPROACH_TIMEOUT_SEC = 4.0   # yaklaşma fazı bu süreyi aşarsa fallback fren

# ---------------------------------------------------------------------------
# Turuncu engel araç (sollama — 20×30×25 cm)
# ---------------------------------------------------------------------------
ORANGE_HSV_LOW  = (5,  140, 80)
ORANGE_HSV_HIGH = (20, 255, 255)  # H üst sınırı 20 → sarı ton (H≥22) ile çakışmaz
ORANGE_MIN_AREA = 1500   # px² — tetiklemek için minimum blob alanı

# ---------------------------------------------------------------------------
# Sollama manevra parametreleri
# ---------------------------------------------------------------------------
OVERTAKING_STEER_BIAS = 60   # sola geçiş için px cinsinden yapay hata
OVERTAKING_CROSS_SEC  = 1.2  # merkez çizgiyi geçme süresi (s)
OVERTAKING_PASS_SEC   = 2.5  # turuncu aracın yanından geçme süresi (s)
OVERTAKING_RETURN_SEC = 1.2  # sağ şeride dönme süresi (s)
OVERTAKING_SPEED      = 40   # sollama sırasında hız (%)

# ---------------------------------------------------------------------------
# Park etme (kırmızı slot — her zaman kırmızı, PDF'te onaylı)
# ---------------------------------------------------------------------------
PARKING_HSV_LOW1  = (0,   120, 80)
PARKING_HSV_HIGH1 = (10,  255, 255)
PARKING_HSV_LOW2  = (160, 120, 80)
PARKING_HSV_HIGH2 = (180, 255, 255)
PARKING_MIN_AREA     = 3000   # park manevrası sırasında min kırmızı blob alanı
PARKING_TRIGGER_AREA = 6000   # PARKING durumuna geçmek için eşik alanı
PARKING_ROI_TOP      = 240    # kırmızı slotları aramak için alt ROI y başlangıcı
# Park bölgesi tetikleyicisi: kırmızı blobun bbox alt-kenarı ROI'nin bu oranından
# büyük olmalı (yakın olduğunu garanti eder, uzaktaki kırmızı objelere takılmaz).
# Ayrıca turuncu engel aynı karede varsa park tetiklenmez (renk overlap koruması).
PARKING_NEAR_BOTTOM_RATIO = 0.70
PARKING_SPEED        = 30     # park ederken hız (%)
PARKING_CENTER_TOL   = 40     # kare merkezine px cinsinden tolerans

# ---------------------------------------------------------------------------
# Sarı araç — sollama YASAĞI bölgesinde karşı şerit engeli (20×45×25 cm)
# ---------------------------------------------------------------------------
# Kural: sarı araçlar (20×45×25 cm) sollama yasağı bölgesine yerleştirilir.
# Turuncu ile çakışmaması için H≥22'den başlıyoruz.
YELLOW_HSV_LOW  = (22, 100, 80)
YELLOW_HSV_HIGH = (38, 255, 255)
YELLOW_MIN_AREA = 1500   # Sarı blob için minimum alan (px²)

# ---------------------------------------------------------------------------
# Levha (işaret tabelası) tespiti — sinyal ROI içinde
# ---------------------------------------------------------------------------
# Mavi arka planlı levhalar: Park (P) ve Çıkmaz Yol (T) işaretleri
# Kılavuza göre levha boyutu: 13 cm genişlik, toplam 20 cm yükseklik (sap dahil)
SIGN_BLUE_HSV_LOW  = (100, 120, 80)   # Mavi levha alt HSV eşiği
SIGN_BLUE_HSV_HIGH = (130, 255, 255)  # Mavi levha üst HSV eşiği
SIGN_MIN_AREA      = 200              # Küçük levhalar için düşük alan eşiği (px²)

# ---------------------------------------------------------------------------
# Yansıma direnci — CLAHE + sütun sürekliliği (lane.py)
# ---------------------------------------------------------------------------
# CLAHE (Contrast Limited Adaptive Histogram Equalization):
#   Spot ışık / parlak zemin yansımalarını normalize eder.
#   clipLimit: 1.0 = kapalı  |  2.5 = dengeli  |  4.0 = güçlü (gürültü artar)
CLAHE_CLIP_LIMIT      = 1.0   # stadyum ışığı: düşük = yansıma amplifikasyonu azalır
CLAHE_TILE_SIZE       = 8     # CLAHE kutucuk boyutu (piksel, 8 = önerilen)

# Sütun sürekliliği ağırlığı:
#   Kuş bakışı görüntüsünde bir sütun ancak LANE_CONTINUITY_RATIO * yükseklik kadar
#   beyaz piksel içeriyorsa tam ağırlık alır; daha azsa ağırlık orantılı düşürülür.
#   Şerit çizgileri dikey yönde sürekli → yüksek ağırlık.
#   Noktasal yansımalar → düşük ağırlık → histogram'dan baskılanır.
LANE_CONTINUITY_RATIO = 0.35  # stadyum yansıması: yüksek = blob filtresi güçlü, çizgiler kalır

# ---------------------------------------------------------------------------
# Çift bölge şerit takibi (yakın / uzak ağırlıklı hata)
# ---------------------------------------------------------------------------
# Kuş bakışı dikey olarak üç bölgeye ayrılır:
#   Üst  LANE_FAR_RATIO   → uzak görüş  : dönüş tahmini (look-ahead)
#   Orta                  → kullanılmaz
#   Alt  LANE_NEAR_RATIO  → yakın görüş : anlık yanal konum / ortalama
#
# Nihai hata = LANE_NEAR_WEIGHT × yakın_hata + LANE_FAR_WEIGHT × uzak_hata
# Toplamları 1.0 olması gerekmez; eksik bölge varsa diğeri tek başına kullanılır.
LANE_FAR_RATIO   = 0.35   # Kuş bakışının üst bu oranı = uzak görüş
LANE_NEAR_RATIO  = 0.40   # Kuş bakışının alt bu oranı = yakın görüş
LANE_FAR_WEIGHT  = 0.60   # Uzak hata ağırlığı  (dönüş öngörüsü)
LANE_NEAR_WEIGHT = 0.40   # Yakın hata ağırlığı (anlık ortalama)
