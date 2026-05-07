# Otonom Araç — Parametre Ayar Rehberi

> **Amaç:** Farklı koşullarda hangi parametreyi neden değiştireceğinizi bilmenizi sağlamak.  
> **config.py** içindeki tüm kritik parametreler burada açıklanmıştır.

---

## İçindekiler

1. [Hızlı Karar Rehberi](#1-hızlı-karar-rehberi)
2. [PID Denetleyici](#2-pid-denetleyici)
3. [Şerit Tespiti & HSV](#3-şerit-tespiti--hsv)
4. [Motor & Hız](#4-motor--hız)
5. [Şerit Kayıp Failsafe](#5-şerit-kayıp-failsafe)
6. [Durum Makinesi Zamanlaması](#6-durum-makinesi-zamanlaması)
7. [Sollama & Park](#7-sollama--park)
8. [Yarış Günü Kontrol Listesi](#8-yarış-günü-kontrol-listesi)
9. [Semptom → Çözüm Tablosu](#9-semptom--çözüm-tablosu)
10. [Mevcut vs. Önerilen Değerler](#10-mevcut-vs-önerilen-değerler)

---

## 1. Hızlı Karar Rehberi

> Sorununuzu bulun, doğrudan ilgili bölüme atlayın.

| Semptom | Önce Bak | Bölüm |
|---|---|---|
| Araç düz giderken sağa-sola sallanıyor | `KD`, `DERIV_CAP` | [§2](#2-pid-denetleyici) |
| Araç virajda geç dönüyor / şeritten çıkıyor | `KP`, `KP_LARGE_ERROR_MULT` | [§2](#2-pid-denetleyici) |
| Karanlık ortamda şerit bulunamıyor | `WHITE_HSV_LOW_DARK`, `CLAHE_CLIP_LIMIT` | [§3](#3-şerit-tespiti--hsv) |
| Parlak / yansımalı ortamda şerit kayıyor | `WHITE_HSV_LOW_BRIGHT`, `CLAHE_CLIP_LIMIT` | [§3](#3-şerit-tespiti--hsv) |
| Araç genel olarak yavaş / virajda duruyor | `BASE_SPEED`, `MIN_SPEED` | [§4](#4-motor--hız) |
| Araç genel olarak çok hızlı / kontrolsüz | `BASE_SPEED`, `K_SPEED` | [§4](#4-motor--hız) |
| Şerit kayınca araç çok sapıyor | `LANE_LOST_TURN_SEC`, `LANE_LOST_TURN_BIAS` | [§5](#5-şerit-kayıp-failsafe) |
| Yaya geçidinde erken / geç duruyor | `EVENT_NEAR_ROI_RATIO`, `EVENT_DEBOUNCE_FRAMES` | [§6](#6-durum-makinesi-zamanlaması) |
| Sollama çok erken / geç bitiyor | `OVERTAKING_PASS_SEC`, `OVERTAKING_CROSS_SEC` | [§7](#7-sollama--park) |
| Araç bir tarafa doğal olarak çekiyor | `LEFT_TRIM_*`, `RIGHT_TRIM_*` | [§4](#4-motor--hız) |

---

## 2. PID Denetleyici

> **Dosya:** `config.py` → satır 64–98  
> **Bağlantılı kod:** `controller.py`

### Parametreler

#### `KP` — Oransal Kazanç
```
Mevcut: 0.30
```
- **Ne yapar:** Anlık hataya doğrudan tepki verir. `error = 50px` ise `correction = KP × 50`.
- **Artırınca:** Araç hatayı daha agresif düzeltir → virajlarda daha hızlı tepki.
- **Azaltınca:** Araç daha yumuşak düzeltir → salınım azalır, virajlarda geç tepki.
- **Kritik Eşik:** `KP > 0.40` ise düz yolda salınım başlayabilir.

| Durum | Önerilen KP |
|---|---|
| Salınım var, düz yolda sağa-sola | `0.20–0.25` |
| Virajlarda geç tepki | `0.33–0.38` |
| Normal / dengeli | `0.28–0.32` |

---

#### `KD` — Türevsel Kazanç
```
Mevcut: 0.45
```
- **Ne yapar:** Hatanın *değişim hızına* tepki verir. Salınımı önler.
- **Artırınca:** Ani hata değişimlerine sert tepki → düz yolda gürültülü error'larda salınım.
- **Azaltınca:** Daha yumuşak → salınım azalır, ama viraj geçişlerinde kayma olabilir.
- **⚠️ En kritik parametre: Salınımın ana nedeni genellikle KD çok yüksek olmasıdır.**

| Durum | Önerilen KD |
|---|---|
| Düz yolda sürekli sağa-sola | `0.25–0.35` |
| Virajlarda kontrolsüz | `0.40–0.50` |
| Normal / dengeli | `0.35–0.42` |

---

#### `KI` — İntegral Kazancı
```
Mevcut: 0.04
```
- **Ne yapar:** Sürekli sapmayı (kalıcı hatayı) giderir. Özellikle uzun virajlarda etkili.
- **Artırınca:** Kalıcı sapma daha hızlı kapanır → ama salınım riski artar.
- **Azaltınca:** Daha güvenli, ama uzun virajda dış şeride kayma olabilir.
- **Anti-windup:** `INTEGRAL_MAX = 50.0` ile sınırlı. Uzun düzlüklerde bias birikmez.

| Durum | Önerilen KI |
|---|---|
| Uzun virajda şeritten dışa kayıyor | `0.05–0.08` |
| Salınım var / düz yol | `0.01–0.02` |
| Normal | `0.03–0.05` |

---

#### `DERIV_CAP` — Türev Sınırı
```
Mevcut: 150
```
- **Ne yapar:** Derivative değerini bu sınırla keser. Ani gürültülü error değişimlerinde aşırı tepkiyi önler.
- **Azaltınca:** Salınım azalır, daha yumuşak sürüş.
- **Artırınca:** Viraj girişlerinde daha hızlı tepki, ama gürültülü ortamda salınım artar.

| Durum | Önerilen DERIV_CAP |
|---|---|
| Gürültülü şerit / salınım | `60–90` |
| Keskin virajlar / hızlı pist | `120–180` |
| Normal | `80–100` |

---

#### `KP_LARGE_ERROR_MULT` / `KD_LARGE_ERROR_MULT`
```
Mevcut: KP × 1.3, KD × 1.2   (|error| > 30px iken devreye girer)
```
- **Ne yapar:** Araç şeritten çok saptığında (`|error| > 30px`) kazançları otomatik artırır.
- **Azaltınca:** Büyük sapmalar daha yavaş düzeltilir ama daha kararlı.
- **Artırınca:** Büyük sapmalar hızlı düzeltilir ama salınım riski artar.

---

#### `DERIV_SLOWDOWN_THRESHOLD` / `DERIV_MEDIUM_THRESHOLD`
```
Mevcut: 50 / 30
```
- **Ne yapar:** Derivative bu eşiği geçince hız düşürülür (yavaş viraj girişi).
- **Azaltınca:** Araç virajlara daha erken yavaşlar → güvenli ama yavaş.
- **Artırınca:** Daha hızlı viraj girişi → puan için iyi ama şeritten çıkabilir.

---

## 3. Şerit Tespiti & HSV

> **Dosya:** `config.py` → satır 28–62, 264–293  
> **Bağlantılı kod:** `lane.py`

### 3.1 Adaptif HSV Profilleri

Sistem otomatik olarak kamera görüntüsünün parlaklık ortalamasına (`V_mean`) göre profil seçer:

```
V_mean < 100   →  DARK  profili  (karanlık ortam)
100 ≤ V_mean ≤ 200  →  NORMAL profili (normal ışık)
V_mean > 200   →  BRIGHT profili (parlak / yansımalı)
```

#### `WHITE_HSV_LOW_DARK` / `WHITE_HSV_HIGH_DARK`
```
Mevcut: (0, 0, 80) / (180, 100, 255)
```
- **Karanlık ortam için** (kapalı alan, düşük ışık, akşam).
- `V` alt sınırını (3. değer) düşürmek → daha koyu beyazları da şerit kabul et.
- **Dikkat:** Çok düşürünce zemin gürültüsü de şerit sanılır.

| Işık Koşulu | Önerilen LOW | Önerilen HIGH |
|---|---|---|
| Çok karanlık (V < 80) | `(0, 0, 55)` | `(180, 130, 255)` |
| Karanlık (80–100) | `(0, 0, 70)` | `(180, 110, 255)` |
| **Mevcut** | `(0, 0, 80)` | `(180, 100, 255)` |

---

#### `WHITE_HSV_LOW_NORMAL` / `WHITE_HSV_HIGH_NORMAL`
```
Mevcut: (0, 0, 90) / (180, 110, 255)
```
- **Normal iç mekan ışığı** için temel profil.
- `S` üst sınırını (2. değer) artırmak → hafif renkli zeminleri de yakalar (riskli).

| Işık Koşulu | Önerilen LOW | Önerilen HIGH |
|---|---|---|
| Soluk şerit çizgileri | `(0, 0, 75)` | `(180, 130, 255)` |
| **Mevcut** | `(0, 0, 90)` | `(180, 110, 255)` |
| Net şeritler | `(0, 0, 100)` | `(180, 90, 255)` |

---

#### `WHITE_HSV_LOW_BRIGHT` / `WHITE_HSV_HIGH_BRIGHT`
```
Mevcut: (0, 0, 160) / (180, 60, 255)
```
- **Parlak ortam, yansıma, flaş ışığı** için.
- `V` alt sınırını düşürmek → parlak ortamda daha fazla beyaz tonu yakala.
- `S` üst sınırını artırmak → parlak yansımalardan ayrıştırma.

| Işık Koşulu | Önerilen LOW | Önerilen HIGH |
|---|---|---|
| Çok parlak / flaş | `(0, 0, 140)` | `(180, 80, 255)` |
| **Mevcut** | `(0, 0, 160)` | `(180, 60, 255)` |
| Spot yansıma sorunu | `(0, 0, 170)` | `(180, 50, 255)` |

---

### 3.2 CLAHE (Kontrast Normalizasyonu)

#### `CLAHE_CLIP_LIMIT`
```
Mevcut: 2.5
```
- **Ne yapar:** Görüntüdeki yerel kontrastı artırır. Spot ışık ve yansımaları bastırır.
- **1.0** = kapalı (etkisiz)
- **2.5** = dengeli (varsayılan)
- **4.0** = güçlü (karanlık ortam iyi, ama gürültü artar)

| Ortam | Önerilen CLAHE_CLIP_LIMIT |
|---|---|
| Parlak / yansımalı | `3.0–4.0` |
| Normal | `2.0–3.0` |
| Karanlık | `3.5–4.5` |

---

### 3.3 Şerit Sinyali Eşiği

#### `MIN_LANE_SIGNAL`
```
Mevcut: 200
```
- **Ne yapar:** Histogram tepe noktasının bu değerin altında kalması halinde şerit "bulunamadı" sayılır.
- **Azaltınca:** Soluk / zayıf şeritler de kabul edilir → daha az şerit kaybı.
- **Artırınca:** Sadece güçlü sinyaller kabul edilir → daha güvenilir ama şerit kaybı artar.

| Şerit Kalitesi | Önerilen MIN_LANE_SIGNAL |
|---|---|
| Soluk / eski şeritler | `120–160` |
| **Mevcut (normal)** | `200` |
| Net / taze şeritler | `250–300` |

---

### 3.4 Şerit Hafızası

#### `LANE_MEMORY_FRAMES`
```
Mevcut: 25  (~1 saniye @ 25 fps)
```
- **Ne yapar:** Şerit sinyal kaybı sonrası bu kadar kare eski konumu kullanmaya devam eder.
- **Artırınca:** Geçici kaybı tolere eder ama araba hareket ediyorsa eski konum yanıltıcı olabilir.
- **Azaltınca:** Daha çabuk "şerit yok" diyor → failsafe devreye girer.

| Durum | Önerilen |
|---|---|
| Hızlı araç / keskin viraj | `10–15` |
| **Mevcut** | `25` |
| Yavaş araç / düz pist | `30–40` |

---

### 3.5 Uzak / Yakın Görüş Ağırlıkları

#### `LANE_FAR_WEIGHT` / `LANE_NEAR_WEIGHT`
```
Mevcut: FAR = 0.60, NEAR = 0.40
```
- **FAR (uzak):** İlerideki şerit pozisyonunu önceden görür → viraj tahmini.
- **NEAR (yakın):** Anlık konumu ölçer → doğruluk.
- **FAR ağırlığı artınca:** Araç virajlara daha erken tepki verir.
- **NEAR ağırlığı artınca:** Anlık pozisyon daha önemli → düz yolda daha stabil.

| Pist Tipi | FAR | NEAR |
|---|---|---|
| Keskin virajlı | `0.65–0.70` | `0.30–0.35` |
| **Mevcut** | `0.60` | `0.40` |
| Uzun düzlük | `0.40–0.50` | `0.50–0.60` |

---

### 3.6 Sütun Sürekliliği

#### `LANE_CONTINUITY_RATIO`
```
Mevcut: 0.15
```
- **Ne yapar:** Yansıma / gürültü filtresi. Dikey yönde yeterince sürekli olmayan beyaz pikselleri bastırır.
- **Azaltınca:** Daha permissif → kesik şerit çizgileri de kabul edilir.
- **Artırınca:** Daha katı → noktasal yansımalar bastırılır ama kesik şeritlerde sinyal kaybolabilir.

---

## 4. Motor & Hız

> **Dosya:** `config.py` → satır 88–108  
> **Bağlantılı kod:** `motor.py`, `controller.py`

### `BASE_SPEED`
```
Mevcut: 62  (hata = 0 iken seyir hızı %)
```
- **Ne yapar:** Araç düz giderken hedeflenen hız.
- **Artırınca:** Daha hızlı → puan için iyi ama şerit takibi zorlaşır.
- **Azaltınca:** Daha yavaş → daha stabil sürüş, PID daha kolay kontrol eder.

| Pist / Deneyim | Önerilen BASE_SPEED |
|---|---|
| İlk test / kalibrasyon | `40–45` |
| Kararlı sürüş | `50–55` |
| **Mevcut** | `62` |
| Yarış / hız odaklı | `65–75` |

---

### `MIN_SPEED`
```
Mevcut: 25
```
- **Ne yapar:** Viraj ve yavaşlama durumlarında alt hız sınırı. Araç bu hızın altına düşmez.
- **Artırınca:** Virajlarda bile minimum hız korunur → durmama garantisi artar.
- **Azaltınca:** Virajlarda çok yavaşlayabilir → yerinde dönme riski.

---

### `K_SPEED`
```
Mevcut: 0.45   →   hız = BASE_SPEED - K_SPEED × |error|
```
- **Ne yapar:** Hata büyüdükçe hızı otomatik düşürür.
- **Artırınca:** Hataya daha duyarlı hız düşüşü → virajlarda daha çok yavaşlar.
- **Azaltınca:** Hız daha sabit kalır → hızlı pist, ama virajda kayabilir.

---

### Motor Trim (Mekanik Dengesizlik Düzeltme)

#### `LEFT_TRIM_LOW`, `LEFT_TRIM_HIGH`, `RIGHT_TRIM_LOW`, `RIGHT_TRIM_HIGH`
```
Mevcut: Hepsi 1.0  (trim yok)
```
- **Ne yapar:** Sol ve sağ motorların mekanik farklılığını giderir.
- **Araç sola çekiyorsa:** `LEFT_TRIM_LOW` ve `LEFT_TRIM_HIGH` değerlerini `0.95–0.98`'e düşür.
- **Araç sağa çekiyorsa:** `RIGHT_TRIM_LOW` ve `RIGHT_TRIM_HIGH` değerlerini `0.95–0.98`'e düşür.

**Test Yöntemi:**
1. `python motor_balance_test.py` çalıştır.
2. Düz çizgide araç hangi tarafa sapıyor?
3. O tarafın trim değerini `0.02–0.05` azalt.
4. Test et, tekrarla.

| Durum | Trim Değeri |
|---|---|
| Motor çok güçlü | `0.90–0.95` |
| Motor biraz güçlü | `0.95–0.99` |
| **Dengeli (mevcut)** | `1.00` |
| Motor biraz zayıf | `1.01–1.05` |

---

### `DEAD_ZONE_MIN_PWM`
```
Mevcut: 30
```
- **Ne yapar:** Motor ölü bölgesini aşan minimum PWM değeri. Küçük düzeltme komutları bu değere yükseltilir.
- **Motorunuzun ölü bölgesi daha yüksekse:** Bu değeri artırın (örn. `35–40`).

---

## 5. Şerit Kayıp Failsafe

> **Dosya:** `config.py` → satır 194–198

#### `LANE_LOST_TURN_SEC`
```
Mevcut: 3.5 saniye
```
- **Ne yapar:** Şerit kaybolduğunda bu süre boyunca son dönüş yönünde devam eder. Süre dolunca **DURUR**.
- **Azaltınca:** Daha erken durur → güvenli ama pist biliyorsa fazla duruyor.
- **Artırınca:** Şerit bulamasa bile dönmeye devam eder → uzun süre dönüp şeridi bulabilir.

| Durum | Önerilen |
|---|---|
| Güvenlik odaklı | `1.5–2.5` |
| **Mevcut** | `3.5` |
| Kısa şerit kayıpları için | `4.0–5.0` |

---

#### `LANE_LOST_TURN_BIAS`
```
Mevcut: 100 px
```
- **Ne yapar:** Şerit kayıpken uygulanan yapay hata büyüklüğü. Yön `prev_error` işaretinden alınır.
- **Artırınca:** Daha sert dönüş → şeridi daha hızlı bulur ama fazla sapar.
- **Azaltınca:** Daha yumuşak arama → daha az sapma.

---

## 6. Durum Makinesi Zamanlaması

> **Dosya:** `config.py` → satır 200–211

| Parametre | Mevcut | Kural | Değiştirilebilir mi? |
|---|---|---|---|
| `CROSSWALK_WAIT_SEC` | 5.0 s | ≥ 5 s (3.4.2) | ❌ Kural gereği değiştirme |
| `HEMZEMIN_WAIT_SEC` | 5.0 s | ≥ 5 s (3.4.4) | ❌ Kural gereği değiştirme |
| `SPEED_BUMP_SLOW_SEC` | 1.5 s | — | ✅ Ayarlanabilir |
| `SPEED_BUMP_SPEED` | 25% | — | ✅ Ayarlanabilir |
| `APPROACH_SPEED` | 35% | — | ✅ Ayarlanabilir |
| `APPROACH_TIMEOUT_SEC` | 4.0 s | — | ✅ Ayarlanabilir |

#### `EVENT_DEBOUNCE_FRAMES`
```
Mevcut: 6 kare
```
- **Ne yapar:** Bir olayın gerçek sayılması için kaç ardışık karede görünmesi gerektiği.
- **Artırınca:** Yanlış alarm azalır ama tepki geç gelir.
- **Azaltınca:** Daha hızlı tepki ama yanlış alarm riski artar.

---

## 7. Sollama & Park

> **Dosya:** `config.py` → satır 213–244

### Sollama Parametreleri

```python
OVERTAKING_STEER_BIAS = 60    # sola geçiş için yapay hata (px)
OVERTAKING_CROSS_SEC  = 1.2   # orta çizgiyi geçme süresi (s)
OVERTAKING_PASS_SEC   = 2.5   # engel aracın yanından geçme süresi (s)
OVERTAKING_RETURN_SEC = 1.2   # sağ şeride dönme süresi (s)
OVERTAKING_SPEED      = 40    # sollama hızı (%)
```

**Ayar İpuçları:**
- Pist kısa / engel yakınsa `OVERTAKING_CROSS_SEC` ve `OVERTAKING_RETURN_SEC` azaltılabilir.
- Araç engelin yanına tam gelemiyor → `OVERTAKING_PASS_SEC` artır.
- Sollama sırasında şeritten çıkıyor → `OVERTAKING_STEER_BIAS` azalt (`50–55`).

---

### Park Parametreleri

```python
PARKING_MIN_AREA     = 3000   # min kırmızı blob alanı (px²)
PARKING_SPEED        = 30     # park hızı (%)
PARKING_CENTER_TOL   = 40     # merkeze tolerans (px)
```

- Kırmızı slot görünüyor ama park tetiklenmiyor → `PARKING_MIN_AREA` azalt.
- Park tam ortaya gelemiyor → `PARKING_CENTER_TOL` azalt (daha hassas ama zor).

---

## 8. Yarış Günü Kontrol Listesi

### ☀️ Aydınlık / Parlak Ortam

```python
CLAHE_CLIP_LIMIT     = 3.0    # 2.5 → 3.0
WHITE_HSV_LOW_BRIGHT = (0, 0, 140)   # 160 → 140
WHITE_HSV_HIGH_BRIGHT= (180, 80, 255) # 60S → 80S
MIN_LANE_SIGNAL      = 180    # 200 → 180
```

### 🌑 Karanlık / Kapalı Alan

```python
CLAHE_CLIP_LIMIT      = 4.0   # 2.5 → 4.0
WHITE_HSV_LOW_DARK    = (0, 0, 60)   # 80 → 60
WHITE_HSV_HIGH_DARK   = (180, 130, 255)
MIN_LANE_SIGNAL       = 150   # 200 → 150
LANE_CONTINUITY_RATIO = 0.10  # 0.15 → 0.10
```

### ⚡ Hız Odaklı (Süre Puanı)

```python
BASE_SPEED = 65–70   # 62'den artır
KD         = 0.35    # salınım kontrolü
DERIV_CAP  = 100     # 80'den artır (hızlı tepki)
```

### 🛡️ Güvenlik Odaklı (Şerit Kaybı Riski)

```python
BASE_SPEED           = 50    # 62 → 50
KD                   = 0.28  # 0.45 → 0.28
LANE_LOST_TURN_SEC   = 2.0   # 3.5 → 2.0
LANE_MEMORY_FRAMES   = 15    # 25 → 15
```

### 🔧 Yarış Öncesi 5 Dakika Kalibrasyonu

1. `python calibrate.py` → perspektif noktalarını doğrula
2. `python camera.py` → pistte `V_mean` değerini oku, HSV profili seç
3. `python motor_balance_test.py` → araç düz gidiyor mu?
4. `python pd_tune.py` → KP/KD ince ayarı
5. `main.py` ile kısa test turu → log'a bak, `std_sapma` değerini kontrol et

---

## 9. Semptom → Çözüm Tablosu

| Semptom | Kök Neden | Çözüm |
|---|---|---|
| Düz yolda sürekli ±sallanıyor | `KD` çok yüksek veya `DERIV_CAP` çok geniş | KD: `0.45→0.28`, DERIV_CAP: `150→80` |
| Virajlarda şeritten çıkıyor | `KP` düşük veya hız çok yüksek | KP: `+0.05`, BASE_SPEED: `-10` |
| Şerit bulunamıyor (karanlık) | HSV V eşiği çok yüksek | `WHITE_HSV_LOW_DARK` V değeri: düşür |
| Şerit bulunamıyor (parlak) | CLAHE yetersiz / yansıma | CLAHE_CLIP_LIMIT: artır |
| Araç sola çekiyor (motor) | Sol motor daha güçlü | `LEFT_TRIM_LOW = 0.95` |
| Araç sağa çekiyor (motor) | Sağ motor daha güçlü | `RIGHT_TRIM_LOW = 0.95` |
| Hemzemin / yaya yanlış tetikliyor | Debounce yetersiz | `EVENT_DEBOUNCE_FRAMES`: `6→10` |
| Hemzemin hiç tetiklenmiyor | Debounce çok uzun | `EVENT_DEBOUNCE_FRAMES`: `6→4` |
| Sollama bitmiyor / araç şeride dönemiyor | `OVERTAKING_RETURN_SEC` kısa | `1.2→1.8` |
| Park tetiklenmiyor | Blob alanı küçük | `PARKING_MIN_AREA`: `3000→2000` |
| Şerit kaybında araç çok sapıyor | `LANE_LOST_TURN_BIAS` çok yüksek | `100→70` |

---

## 10. Mevcut vs. Önerilen Değerler

> Şu anki değerler ve bağlama göre önerilen alternatifler.

### 🔴 Kritik Parametreler (En Çok Etkili)

| Parametre | Mevcut | Güvenli | Dengeli | Hız Odaklı |
|---|---|---|---|---|
| `KP` | 0.30 | 0.20 | **0.28** | 0.35 |
| `KD` | 0.45 | 0.25 | **0.32** | 0.45 |
| `KI` | 0.04 | 0.02 | **0.03** | 0.05 |
| `DERIV_CAP` | 150 | 60 | **80** | 130 |
| `BASE_SPEED` | 62 | 45 | **52** | 70 |

### 🟡 Önemli Parametreler (Ortam Bağımlı)

| Parametre | Mevcut | Karanlık | Normal | Parlak |
|---|---|---|---|---|
| `CLAHE_CLIP_LIMIT` | 2.5 | 4.0 | **2.5** | 3.0 |
| `MIN_LANE_SIGNAL` | 200 | 140 | **200** | 220 |
| `LANE_CONTINUITY_RATIO` | 0.15 | 0.10 | **0.15** | 0.18 |
| `LANE_MEMORY_FRAMES` | 25 | 30 | **20** | 15 |

### 🟢 İnce Ayar Parametreleri (Sonradan Optimize Et)

| Parametre | Mevcut | Not |
|---|---|---|
| `K_SPEED` | 0.45 | Viraj hız düşüşü oranı |
| `LANE_FAR_WEIGHT` | 0.60 | Virajlı pist → artır |
| `LANE_NEAR_WEIGHT` | 0.40 | Düz pist → artır |
| `LANE_LOST_TURN_SEC` | 3.5 | Güvenlik için azalt |
| `LANE_LOST_TURN_BIAS` | 100 | Sert dönüş → azalt |

---

> **Son Güncelleme:** 2026-05-04  
> **Araç:** Otonom Şerit Takip Robotu  
> **Bağlantılı Dosyalar:** `config.py`, `controller.py`, `lane.py`, `motor.py`
