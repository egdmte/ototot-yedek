const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  Header, Footer, AlignmentType, HeadingLevel, BorderStyle, WidthType,
  ShadingType, VerticalAlign, PageNumber, LevelFormat, TableOfContents,
} = require("docx");
const fs = require("fs");

// ─── Renkler ────────────────────────────────────────────────────────────────
const C = {
  primary:   "1F3864",  // koyu lacivert
  accent:    "2E75B6",  // orta mavi
  red:       "C00000",  // kritik kırmızı
  yellow:    "FFC000",  // uyarı sarı (hex, fill için)
  green:     "375623",  // tablo başlık yeşil yazı
  greenFill: "E2EFDA",  // açık yeşil arka plan
  redFill:   "FCE4D6",  // açık kırmızı arka plan
  yellowFill:"FFF2CC",  // açık sarı arka plan
  grayFill:  "D9E1F2",  // tablo başlık mavi-gri fill
  white:     "FFFFFF",
  lightGray: "F2F2F2",
  border:    "BFBFBF",
};

// ─── Yardımcılar ────────────────────────────────────────────────────────────
function hLine() {
  return new Paragraph({
    border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: C.accent, space: 1 } },
    spacing: { after: 0 },
    children: [],
  });
}

function spacer(pt = 160) {
  return new Paragraph({ spacing: { before: pt, after: 0 }, children: [] });
}

function bold(text, size = 24, color = "000000") {
  return new TextRun({ text, bold: true, size, color, font: "Arial" });
}

function normal(text, size = 22, color = "000000") {
  return new TextRun({ text, size, color, font: "Arial" });
}

function italic(text, size = 20, color = "555555") {
  return new TextRun({ text, italics: true, size, color, font: "Arial" });
}

function h1(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_1,
    spacing: { before: 300, after: 120 },
    children: [new TextRun({ text, bold: true, size: 32, color: C.primary, font: "Arial" })],
  });
}

function h2(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_2,
    spacing: { before: 240, after: 80 },
    children: [new TextRun({ text, bold: true, size: 26, color: C.accent, font: "Arial" })],
  });
}

function h3(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_3,
    spacing: { before: 180, after: 60 },
    children: [new TextRun({ text, bold: true, size: 24, color: "333333", font: "Arial" })],
  });
}

function para(children, spacing = { before: 60, after: 80 }) {
  return new Paragraph({ spacing, children });
}

function code(text) {
  return new Paragraph({
    spacing: { before: 60, after: 60 },
    shading: { fill: "F2F2F2", type: ShadingType.CLEAR },
    border: {
      left: { style: BorderStyle.SINGLE, size: 12, color: C.accent, space: 8 },
    },
    indent: { left: 360 },
    children: [new TextRun({ text, font: "Courier New", size: 18, color: "333333" })],
  });
}

// ─── Tablo yardımcıları ────────────────────────────────────────────────────
const brd = { style: BorderStyle.SINGLE, size: 4, color: C.border };
const borders = { top: brd, bottom: brd, left: brd, right: brd };

function headerCell(text, widthDxa, fill = C.grayFill) {
  return new TableCell({
    borders,
    width: { size: widthDxa, type: WidthType.DXA },
    shading: { fill, type: ShadingType.CLEAR },
    margins: { top: 80, bottom: 80, left: 120, right: 120 },
    verticalAlign: VerticalAlign.CENTER,
    children: [new Paragraph({
      alignment: AlignmentType.CENTER,
      children: [new TextRun({ text, bold: true, size: 20, font: "Arial", color: "FFFFFF" })],
    })],
  });
}

function cell(text, widthDxa, fill = C.white, bold_ = false, color = "000000", align = AlignmentType.LEFT) {
  return new TableCell({
    borders,
    width: { size: widthDxa, type: WidthType.DXA },
    shading: { fill, type: ShadingType.CLEAR },
    margins: { top: 60, bottom: 60, left: 120, right: 120 },
    verticalAlign: VerticalAlign.CENTER,
    children: [new Paragraph({
      alignment: align,
      children: [new TextRun({ text, bold: bold_, size: 19, font: "Arial", color })],
    })],
  });
}

function makeTable(headers, rows, colWidths, fills = []) {
  const totalW = colWidths.reduce((a, b) => a + b, 0);
  return new Table({
    width: { size: totalW, type: WidthType.DXA },
    columnWidths: colWidths,
    rows: [
      new TableRow({
        tableHeader: true,
        children: headers.map((h, i) => headerCell(h, colWidths[i], C.primary)),
      }),
      ...rows.map((row, ri) =>
        new TableRow({
          children: row.map((txt, ci) =>
            cell(txt, colWidths[ci], fills[ri] || (ri % 2 === 0 ? C.white : C.lightGray))
          ),
        })
      ),
    ],
  });
}

// ─── Belge içeriği ──────────────────────────────────────────────────────────
const children = [

  // Kapak
  spacer(400),
  new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 0, after: 80 },
    children: [new TextRun({ text: "OTONOM ARAC", bold: true, size: 52, color: C.primary, font: "Arial" })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 0, after: 40 },
    children: [new TextRun({ text: "Parametre Ayar Rehberi", bold: true, size: 36, color: C.accent, font: "Arial" })],
  }),
  hLine(),
  spacer(80),
  new Paragraph({
    alignment: AlignmentType.CENTER,
    children: [italic("config.py \u2014 Koşula Göre Karar Rehberi", 22)],
  }),
  spacer(40),
  new Paragraph({
    alignment: AlignmentType.CENTER,
    children: [italic("Son Güncelleme: 2026-05-04", 20)],
  }),
  spacer(600),

  // İçindekiler
  new Paragraph({
    heading: HeadingLevel.HEADING_1,
    pageBreakBefore: true,
    children: [new TextRun({ text: "İçindekiler", bold: true, size: 32, color: C.primary, font: "Arial" })],
  }),
  new TableOfContents("İçindekiler", { hyperlink: true, headingStyleRange: "1-3" }),
  spacer(200),

  // ══════════════════════════════════════════════════════════
  // BÖLÜM 1: Hızlı Karar Rehberi
  // ══════════════════════════════════════════════════════════
  h1("1. Hızlı Karar Rehberi"),
  hLine(),
  spacer(60),
  para([italic("Sorununuzu bulun, doğrudan ilgili bölüme atlayın.")]),
  spacer(60),

  // Renk Açıklaması (Legend)
  new Table({
    width: { size: 8360, type: WidthType.DXA },
    columnWidths: [120, 2600, 120, 2600, 120, 2800],
    rows: [new TableRow({ children: [
      new TableCell({
        borders, width: { size: 120, type: WidthType.DXA },
        shading: { fill: C.greenFill, type: ShadingType.CLEAR },
        margins: { top: 60, bottom: 60, left: 60, right: 60 },
        children: [new Paragraph({ children: [] })],
      }),
      new TableCell({
        borders, width: { size: 2600, type: WidthType.DXA },
        shading: { fill: C.greenFill, type: ShadingType.CLEAR },
        margins: { top: 60, bottom: 60, left: 100, right: 100 },
        children: [new Paragraph({ children: [new TextRun({ text: "Yeşil = Güvenli / Önerilen", bold: true, size: 19, font: "Arial", color: "375623" })] })],
      }),
      new TableCell({
        borders, width: { size: 120, type: WidthType.DXA },
        shading: { fill: C.yellowFill, type: ShadingType.CLEAR },
        margins: { top: 60, bottom: 60, left: 60, right: 60 },
        children: [new Paragraph({ children: [] })],
      }),
      new TableCell({
        borders, width: { size: 2600, type: WidthType.DXA },
        shading: { fill: C.yellowFill, type: ShadingType.CLEAR },
        margins: { top: 60, bottom: 60, left: 100, right: 100 },
        children: [new Paragraph({ children: [new TextRun({ text: "Sarı = Dikkat / Özel Durum", bold: true, size: 19, font: "Arial", color: "7F6000" })] })],
      }),
      new TableCell({
        borders, width: { size: 120, type: WidthType.DXA },
        shading: { fill: C.redFill, type: ShadingType.CLEAR },
        margins: { top: 60, bottom: 60, left: 60, right: 60 },
        children: [new Paragraph({ children: [] })],
      }),
      new TableCell({
        borders, width: { size: 2800, type: WidthType.DXA },
        shading: { fill: C.redFill, type: ShadingType.CLEAR },
        margins: { top: 60, bottom: 60, left: 100, right: 100 },
        children: [new Paragraph({ children: [new TextRun({ text: "Kırmızı = Sorun Var / Riskli", bold: true, size: 19, font: "Arial", color: "C00000" })] })],
      }),
    ]})],
  }),
  spacer(60),

  makeTable(
    ["Semptom", "Önce Bak", "Bölüm"],
    [
      ["Araç düz giderken sağa-sola sallanıyor",      "KD, DERIV_CAP",              "§2 PID"],
      ["Araç virajda geç dönüyor / şeritten çıkıyor", "KP, KP_LARGE_ERROR_MULT",    "§2 PID"],
      ["Karanlık ortamda şerit bulunamıyor",          "WHITE_HSV_LOW_DARK, CLAHE",  "§3 HSV"],
      ["Parlak / yansımalı ortamda şerit kayıyor",    "WHITE_HSV_LOW_BRIGHT, CLAHE","§3 HSV"],
      ["Araç genel olarak yavaş / virajda duruyor",   "BASE_SPEED, MIN_SPEED",      "§4 Motor"],
      ["Araç genel olarak çok hızlı / kontrolsüz",    "BASE_SPEED, K_SPEED",        "§4 Motor"],
      ["Şerit kayınca araç çok sapıyor",              "LANE_LOST_TURN_SEC/BIAS",    "§5 Failsafe"],
      ["Yaya geçidinde erken / geç duruyor",          "EVENT_NEAR_ROI_RATIO",       "§6 Zamanlama"],
      ["Sollama çok erken / geç bitiyor",             "OVERTAKING_PASS_SEC",        "§7 Sollama"],
      ["Araç bir tarafa doğal olarak çekiyor",        "LEFT/RIGHT_TRIM_*",          "§4 Motor"],
    ],
    [4200, 2600, 1560],
  ),

  // ══════════════════════════════════════════════════════════
  // BÖLÜM 2: PID
  // ══════════════════════════════════════════════════════════
  spacer(120),
  h1("2. PID Denetleyici"),
  hLine(),
  para([italic("Dosya: config.py \u2014 Bağlantılı kod: controller.py")]),
  spacer(80),

  h2("2.1  KP \u2014 Oransal Kazanç"),
  code("Mevcut: KP = 0.30"),
  para([
    normal("Anlık hataya doğrudan tepki verir. "),
    bold("Artırınca:"), normal(" virajlarda hızlı tepki ama sallanma riski.  "),
    bold("Azaltınca:"), normal(" yumuşak düzeltme, sallanma azalır."),
  ]),
  para([bold("⚠  KP > 0.40 ise düz yolda sallanım başlayabilir.", 20, C.red)]),
  spacer(40),
  makeTable(
    ["Durum", "Önerilen KP"],
    [
      ["Sallanım var \u2014 düz yolda sağa-sola", "0.20 \u2013 0.25"],
      ["Virajlarda geç tepki",                   "0.33 \u2013 0.38"],
      ["Normal / dengeli",                        "0.28 \u2013 0.32"],
    ],
    [5800, 2560],
    [C.redFill, C.yellowFill, C.greenFill],
  ),

  spacer(100),
  h2("2.2  KD \u2014 Türevsel Kazanç"),
  code("Mevcut: KD = 0.45"),
  para([
    normal("Hatanın değişim hızına tepki verir, sallanımı önler. "),
    bold("⚠  Sallanımın ana nedeni genellikle KD çok yüksek olmasıdır.", 20, C.red),
  ]),
  spacer(40),
  makeTable(
    ["Durum", "Önerilen KD"],
    [
      ["Düz yolda sürekli sağa-sola sallanıyor", "0.25 \u2013 0.35"],
      ["Virajlarda kontrolsüz",                  "0.40 \u2013 0.50"],
      ["Normal / dengeli",                        "0.35 \u2013 0.42"],
    ],
    [5800, 2560],
    [C.redFill, C.yellowFill, C.greenFill],
  ),

  spacer(100),
  h2("2.3  KI \u2014 İntegral Kazancı"),
  code("Mevcut: KI = 0.04   |   INTEGRAL_MAX = 50.0"),
  para([normal("Sürekli sapmayı (kalıcı hatayı) giderir. Anti-windup ile sınırlıdır.")]),
  spacer(40),
  makeTable(
    ["Durum", "Önerilen KI"],
    [
      ["Uzun virajda şeritten dışa kayıyor", "0.05 \u2013 0.08"],
      ["Sallanım var / düz yol",             "0.01 \u2013 0.02"],
      ["Normal",                             "0.03 \u2013 0.05"],
    ],
    [5800, 2560],
    [C.yellowFill, C.redFill, C.greenFill],
  ),

  spacer(100),
  h2("2.4  DERIV_CAP \u2014 Türev Sınırı"),
  code("Mevcut: DERIV_CAP = 150"),
  para([normal("Ani gürültülü hata değişimlerinde aşırı tepkiyi keser.")]),
  spacer(40),
  makeTable(
    ["Durum", "Önerilen DERIV_CAP"],
    [
      ["Gürültülü şerit / sallanım", "60 \u2013 90"],
      ["Keskin virajlar / hızlı pist", "120 \u2013 180"],
      ["Normal", "80 \u2013 100"],
    ],
    [5800, 2560],
    [C.redFill, C.yellowFill, C.greenFill],
  ),

  spacer(100),
  h2("2.5  Dinamik Kazanç Çarpanları"),
  code("|error| > 30 px iken devreye girer\nKP_LARGE_ERROR_MULT = 1.3\nKD_LARGE_ERROR_MULT = 1.2"),
  para([normal("Büyük sapmada kazançları otomatik artırır. Azaltmak daha kararlı ama yavaş düzeltme sağlar.")]),

  spacer(100),
  h2("2.6  Hız-Türev Eşikleri"),
  code("DERIV_SLOWDOWN_THRESHOLD = 50\nDERIV_MEDIUM_THRESHOLD   = 30"),
  para([normal("Türev bu eşiği geçince hız düşürülür. Azaltmak erken yavaşlatır (güvenli ama yavaş).")]),

  // ══════════════════════════════════════════════════════════
  // BÖLÜM 3: HSV
  // ══════════════════════════════════════════════════════════
  spacer(120),
  h1("3. Şerit Tespiti & HSV"),
  hLine(),
  para([italic("Dosya: config.py \u2014 Bağlantılı kod: lane.py")]),
  spacer(80),

  h2("3.1  Adaptif HSV Profil Seçimi"),
  para([normal("Sistem kamera görüntüsünün parlaklık ortalamasına (V_mean) göre otomatik profil seçer:")]),
  spacer(40),
  makeTable(
    ["V_mean Aralığı", "Seçilen Profil", "Tipik Ortam"],
    [
      ["V_mean < 100",          "DARK profili",   "Kapalı alan, gece, düşük ışık"],
      ["100 \u2264 V \u2264 200","NORMAL profili", "Normal iç mekan, gündüz"],
      ["V_mean > 200",          "BRIGHT profili", "Parlak, yansımalı, flaş ışığı"],
    ],
    [2400, 2400, 3560],
  ),

  spacer(80),
  h3("DARK Profili (Karanlık Ortam)"),
  code("Mevcut: WHITE_HSV_LOW_DARK  = (0, 0, 80)\n        WHITE_HSV_HIGH_DARK = (180, 100, 255)"),
  spacer(40),
  makeTable(
    ["Işık Koşulu", "Önerilen LOW", "Önerilen HIGH"],
    [
      ["Çok karanlık (V < 80)",  "(0, 0, 55)",  "(180, 130, 255)"],
      ["Karanlık (80\u2013100)", "(0, 0, 70)",  "(180, 110, 255)"],
      ["Mevcut",                 "(0, 0, 80)",  "(180, 100, 255)"],
    ],
    [2600, 2600, 3160],
    [C.yellowFill, C.greenFill, C.lightGray],
  ),

  spacer(80),
  h3("NORMAL Profili (Normal Işık)"),
  code("Mevcut: WHITE_HSV_LOW_NORMAL  = (0, 0, 90)\n        WHITE_HSV_HIGH_NORMAL = (180, 110, 255)"),
  spacer(40),
  makeTable(
    ["Işık Koşulu", "Önerilen LOW", "Önerilen HIGH"],
    [
      ["Soluk şerit çizgileri", "(0, 0, 75)",  "(180, 130, 255)"],
      ["Mevcut (normal)",       "(0, 0, 90)",  "(180, 110, 255)"],
      ["Net şeritler",          "(0, 0, 100)", "(180, 90, 255)"],
    ],
    [2600, 2600, 3160],
    [C.yellowFill, C.greenFill, C.lightGray],
  ),

  spacer(80),
  h3("BRIGHT Profili (Parlak / Flaş)"),
  code("Mevcut: WHITE_HSV_LOW_BRIGHT  = (0, 0, 160)\n        WHITE_HSV_HIGH_BRIGHT = (180, 60, 255)"),
  spacer(40),
  makeTable(
    ["Işık Koşulu", "Önerilen LOW", "Önerilen HIGH"],
    [
      ["Çok parlak / flaş ışığı", "(0, 0, 140)", "(180, 80, 255)"],
      ["Mevcut",                  "(0, 0, 160)", "(180, 60, 255)"],
      ["Spot yansıma sorunu",     "(0, 0, 170)", "(180, 50, 255)"],
    ],
    [2600, 2600, 3160],
    [C.yellowFill, C.greenFill, C.redFill],
  ),

  spacer(100),
  h2("3.2  CLAHE (Kontrast Normalizasyonu)"),
  code("Mevcut: CLAHE_CLIP_LIMIT = 2.5   (1.0 = kapalı | 4.0 = güçlü)"),
  para([normal("Spot ışık ve yansımaları bastırır. Artırınca karanlık ortamda iyileşme, ama gürültü artar.")]),
  spacer(40),
  makeTable(
    ["Ortam", "Önerilen CLAHE_CLIP_LIMIT"],
    [
      ["Parlak / yansımalı", "3.0 \u2013 4.0"],
      ["Normal (mevcut)",    "2.0 \u2013 3.0"],
      ["Karanlık",           "3.5 \u2013 4.5"],
    ],
    [5800, 2560],
  ),

  spacer(100),
  h2("3.3  Şerit Sinyali Eşiği"),
  code("Mevcut: MIN_LANE_SIGNAL = 200"),
  spacer(40),
  makeTable(
    ["Şerit Kalitesi", "Önerilen MIN_LANE_SIGNAL"],
    [
      ["Soluk / eski şeritler",   "120 \u2013 160"],
      ["Normal (mevcut)",         "200"],
      ["Net / taze şeritler",     "250 \u2013 300"],
    ],
    [5800, 2560],
    [C.yellowFill, C.greenFill, C.lightGray],
  ),

  spacer(100),
  h2("3.4  Şerit Hafızası"),
  code("Mevcut: LANE_MEMORY_FRAMES = 25  (~1 saniye @ 25 fps)"),
  spacer(40),
  makeTable(
    ["Durum", "Önerilen"],
    [
      ["Hızlı araç / keskin viraj", "10 \u2013 15"],
      ["Mevcut",                    "25"],
      ["Yavaş araç / düz pist",     "30 \u2013 40"],
    ],
    [5800, 2560],
  ),

  spacer(100),
  h2("3.5  Uzak / Yakın Görüş Ağırlıkları"),
  code("Mevcut: LANE_FAR_WEIGHT = 0.60   LANE_NEAR_WEIGHT = 0.40"),
  spacer(40),
  makeTable(
    ["Pist Tipi", "FAR", "NEAR"],
    [
      ["Keskin virajlı", "0.65 \u2013 0.70", "0.30 \u2013 0.35"],
      ["Mevcut",         "0.60",             "0.40"],
      ["Uzun düzlük",    "0.40 \u2013 0.50", "0.50 \u2013 0.60"],
    ],
    [3800, 2000, 2560],
  ),

  // ══════════════════════════════════════════════════════════
  // BÖLÜM 4: Motor
  // ══════════════════════════════════════════════════════════
  spacer(120),
  h1("4. Motor & Hız"),
  hLine(),
  para([italic("Dosya: config.py \u2014 Bağlantılı kod: motor.py, controller.py")]),
  spacer(80),

  h2("4.1  BASE_SPEED \u2014 Seyir Hızı"),
  code("Mevcut: BASE_SPEED = 62  (hata = 0 iken hedef hız %)"),
  spacer(40),
  makeTable(
    ["Pist / Deneyim", "Önerilen BASE_SPEED"],
    [
      ["İlk test / kalibrasyon",    "40 \u2013 45"],
      ["Kararlı sürüş",             "50 \u2013 55"],
      ["Mevcut",                    "62"],
      ["Yarış / hız odaklı",        "65 \u2013 75"],
    ],
    [5800, 2560],
    [C.greenFill, C.greenFill, C.lightGray, C.redFill],
  ),

  spacer(100),
  h2("4.2  MIN_SPEED / MAX_SPEED / K_SPEED"),
  code("Mevcut: MIN_SPEED = 25 | MAX_SPEED = 85\nhız = BASE_SPEED - K_SPEED × |error|  (K_SPEED = 0.45)"),
  para([normal("K_SPEED artırınca hata büyüdükçe hız daha çok düşer. Virajlarda güvenli ama yavaş.")]),

  spacer(100),
  h2("4.3  Motor Trim (Mekanik Dengesizlik)"),
  code("Mevcut: LEFT_TRIM_LOW=1.0  LEFT_TRIM_HIGH=1.0\n        RIGHT_TRIM_LOW=1.0 RIGHT_TRIM_HIGH=1.0"),
  para([
    bold("Araç sola çekiyorsa:"), normal(" LEFT_TRIM_LOW ve LEFT_TRIM_HIGH \u2192 0.95\u20130.98\n"),
    bold("Araç sağa çekiyorsa:"), normal(" RIGHT_TRIM_LOW ve RIGHT_TRIM_HIGH \u2192 0.95\u20130.98"),
  ]),
  para([italic("Test için: python motor_balance_test.py")]),
  spacer(40),
  makeTable(
    ["Durum", "Trim Değeri"],
    [
      ["Motor çok güçlü",      "0.90 \u2013 0.95"],
      ["Motor biraz güçlü",    "0.95 \u2013 0.99"],
      ["Dengeli (mevcut)",     "1.00"],
      ["Motor biraz zayıf",    "1.01 \u2013 1.05"],
    ],
    [5800, 2560],
  ),

  spacer(100),
  h2("4.4  DEAD_ZONE_MIN_PWM"),
  code("Mevcut: DEAD_ZONE_MIN_PWM = 30"),
  para([normal("Motor ölü bölgesini aşan minimum PWM. Motorunuz 30'un altında tepki vermiyorsa artırın (35\u201340).")]),

  // ══════════════════════════════════════════════════════════
  // BÖLÜM 5: Failsafe
  // ══════════════════════════════════════════════════════════
  spacer(120),
  h1("5. Şerit Kayıp Failsafe"),
  hLine(),
  spacer(80),

  h2("5.1  LANE_LOST_TURN_SEC"),
  code("Mevcut: LANE_LOST_TURN_SEC = 3.5 saniye"),
  spacer(40),
  makeTable(
    ["Durum", "Önerilen"],
    [
      ["Güvenlik odaklı", "1.5 \u2013 2.5"],
      ["Mevcut",          "3.5"],
      ["Uzun şerit kaybı toleransı", "4.0 \u2013 5.0"],
    ],
    [5800, 2560],
    [C.greenFill, C.grayFill, C.yellowFill],
  ),

  spacer(80),
  h2("5.2  LANE_LOST_TURN_BIAS"),
  code("Mevcut: LANE_LOST_TURN_BIAS = 100 px"),
  para([normal("Şerit kayıpken uygulanan yapay hata büyüklüğü. Yön prev_error işaretinden alınır.")]),
  para([
    bold("Artırınca:"), normal(" Daha sert dönüş \u2192 şeridi hızlı bulur ama fazla sapar.  "),
    bold("Azaltınca:"), normal(" Daha yumuşak arama."),
  ]),

  // ══════════════════════════════════════════════════════════
  // BÖLÜM 6: Zamanlama
  // ══════════════════════════════════════════════════════════
  spacer(120),
  h1("6. Durum Makinesi Zamanlaması"),
  hLine(),
  spacer(80),

  makeTable(
    ["Parametre", "Mevcut", "Kural", "Değiştirilebilir?"],
    [
      ["CROSSWALK_WAIT_SEC",  "5.0 s", "\u2265 5 s (3.4.2)", "Hayır \u2014 Kural"],
      ["HEMZEMIN_WAIT_SEC",   "5.0 s", "\u2265 5 s (3.4.4)", "Hayır \u2014 Kural"],
      ["SPEED_BUMP_SLOW_SEC", "1.5 s", "\u2014",             "Evet"],
      ["SPEED_BUMP_SPEED",    "25%",   "\u2014",             "Evet"],
      ["APPROACH_SPEED",      "35%",   "\u2014",             "Evet"],
      ["APPROACH_TIMEOUT_SEC","4.0 s", "\u2014",             "Evet"],
    ],
    [2800, 1200, 1800, 2560],
    [C.redFill, C.redFill, C.greenFill, C.greenFill, C.greenFill, C.greenFill],
  ),

  spacer(80),
  h2("6.1  EVENT_DEBOUNCE_FRAMES"),
  code("Mevcut: EVENT_DEBOUNCE_FRAMES = 6 kare"),
  para([
    bold("Artırınca:"), normal(" Yanlış alarm azalır ama tepki gecikmesi artar.  "),
    bold("Azaltınca:"), normal(" Hızlı tepki ama yanlış alarm riski artar."),
  ]),

  // ══════════════════════════════════════════════════════════
  // BÖLÜM 7: Sollama & Park
  // ══════════════════════════════════════════════════════════
  spacer(120),
  h1("7. Sollama & Park"),
  hLine(),
  spacer(80),

  h2("7.1  Sollama Parametreleri"),
  code("OVERTAKING_STEER_BIAS = 60    # sola geçiş yapay hatası (px)\nOVERTAKING_CROSS_SEC  = 1.2   # orta çizgiyi geçme süresi (s)\nOVERTAKING_PASS_SEC   = 2.5   # engel aracın yanından geçme (s)\nOVERTAKING_RETURN_SEC = 1.2   # sağ şeride dönme süresi (s)\nOVERTAKING_SPEED      = 40    # sollama hızı (%)"),
  spacer(40),
  makeTable(
    ["Sorun", "Çözüm"],
    [
      ["Araç engelin yanına gelemedi",       "OVERTAKING_PASS_SEC \u2192 3.0\u20133.5"],
      ["Sollama bitmiyor / şeride dönemiyor","OVERTAKING_RETURN_SEC \u2192 1.5\u20131.8"],
      ["Sollama sırasında şeritten çıkıyor", "OVERTAKING_STEER_BIAS \u2192 45\u201355"],
    ],
    [4200, 4160],
    [C.redFill, C.redFill, C.redFill],
  ),

  spacer(80),
  h2("7.2  Park Parametreleri"),
  code("PARKING_MIN_AREA  = 3000   # min kırmızı blob alanı (px²)\nPARKING_SPEED     = 30     # park hızı (%)\nPARKING_CENTER_TOL= 40     # merkeze tolerans (px)"),
  spacer(40),
  makeTable(
    ["Sorun", "Çözüm"],
    [
      ["Kırmızı slot görünüyor ama park tetiklenmiyor", "PARKING_MIN_AREA \u2192 2000"],
      ["Park tam ortaya gelemiyor",                     "PARKING_CENTER_TOL \u2192 25\u201330"],
    ],
    [4800, 3560],
    [C.redFill, C.redFill],
  ),

  // ══════════════════════════════════════════════════════════
  // BÖLÜM 8: Yarış Günü
  // ══════════════════════════════════════════════════════════
  spacer(120),
  h1("8. Yarış Günü Kontrol Listesi"),
  hLine(),
  spacer(80),

  h2("8.1  Aydınlık / Parlak Ortam"),
  code("CLAHE_CLIP_LIMIT      = 3.0    # 2.5 \u2192 3.0\nWHITE_HSV_LOW_BRIGHT  = (0, 0, 140)   # 160 \u2192 140\nWHITE_HSV_HIGH_BRIGHT = (180, 80, 255) # 60S \u2192 80S\nMIN_LANE_SIGNAL       = 180    # 200 \u2192 180"),

  spacer(80),
  h2("8.2  Karanlık / Kapalı Alan"),
  code("CLAHE_CLIP_LIMIT      = 4.0    # 2.5 \u2192 4.0\nWHITE_HSV_LOW_DARK    = (0, 0, 60)    # 80 \u2192 60\nWHITE_HSV_HIGH_DARK   = (180, 130, 255)\nMIN_LANE_SIGNAL       = 150    # 200 \u2192 150\nLANE_CONTINUITY_RATIO = 0.10   # 0.15 \u2192 0.10"),

  spacer(80),
  h2("8.3  Hız Odaklı (Süre Puanı)"),
  code("BASE_SPEED = 65    # 62 \u2192 65\u201370\nKD         = 0.35  # sallanım kontrolü\nDERIV_CAP  = 100   # 80 \u2192 100 (hızlı tepki)"),

  spacer(80),
  h2("8.4  Güvenlik Odaklı"),
  code("BASE_SPEED         = 50    # 62 \u2192 50\nKD                 = 0.28  # 0.45 \u2192 0.28\nLANE_LOST_TURN_SEC = 2.0   # 3.5 \u2192 2.0\nLANE_MEMORY_FRAMES = 15    # 25 \u2192 15"),

  spacer(80),
  h2("8.5  Yarış Öncesi 5 Dakika Kalibrasyonu"),
  spacer(40),
  makeTable(
    ["Adım", "Komut", "Amaç"],
    [
      ["1", "python calibrate.py",      "Perspektif noktalarını doğrula"],
      ["2", "python camera.py",          "V_mean oku, HSV profili seç"],
      ["3", "python motor_balance_test.py","Araç düz gidiyor mu?"],
      ["4", "python pd_tune.py",         "KP/KD ince ayarı"],
      ["5", "python main.py",            "Test turu — log'dan std_sapma kontrol et"],
    ],
    [600, 2800, 4960],
  ),

  // ══════════════════════════════════════════════════════════
  // BÖLÜM 9: Semptom Tablosu
  // ══════════════════════════════════════════════════════════
  spacer(120),
  h1("9. Semptom \u2192 Çözüm Tablosu"),
  hLine(),
  spacer(80),

  makeTable(
    ["Semptom", "Kök Neden", "Çözüm"],
    [
      ["Düz yolda sürekli sallanıyor",        "KD yüksek / DERIV_CAP geniş",      "KD: 0.45\u21920.28  DERIV_CAP: 150\u219280"],
      ["Virajlarda şeritten çıkıyor",         "KP düşük / hız yüksek",            "KP: +0.05  BASE_SPEED: -10"],
      ["Şerit yok (karanlık)",                "HSV V eşiği çok yüksek",           "WHITE_HSV_LOW_DARK V: düşür"],
      ["Şerit yok (parlak / yansıma)",        "CLAHE yetersiz",                   "CLAHE_CLIP_LIMIT: artır"],
      ["Araç sola çekiyor",                   "Sol motor daha güçlü",             "LEFT_TRIM_LOW = 0.95"],
      ["Araç sağa çekiyor",                   "Sağ motor daha güçlü",             "RIGHT_TRIM_LOW = 0.95"],
      ["Hemzemin yanlış tetikliyor",          "Debounce yetersiz",                "EVENT_DEBOUNCE_FRAMES: 6\u219210"],
      ["Hemzemin hiç tetiklenmiyor",          "Debounce çok uzun",               "EVENT_DEBOUNCE_FRAMES: 6\u21924"],
      ["Sollama bitmiyor",                    "RETURN_SEC kısa",                  "OVERTAKING_RETURN_SEC: 1.2\u21921.8"],
      ["Park tetiklenmiyor",                  "Blob alanı küçük",                 "PARKING_MIN_AREA: 3000\u21922000"],
      ["Şerit kaybında araç çok sapıyor",     "TURN_BIAS yüksek",                "LANE_LOST_TURN_BIAS: 100\u219270"],
    ],
    [2600, 2100, 3660],
  ),

  // ══════════════════════════════════════════════════════════
  // BÖLÜM 10: Karşılaştırma Tablosu
  // ══════════════════════════════════════════════════════════
  spacer(120),
  h1("10. Mevcut vs. Önerilen Değerler"),
  hLine(),
  spacer(80),

  h2("10.1  Kritik Parametreler"),
  spacer(40),
  makeTable(
    ["Parametre", "Mevcut", "Güvenli", "Dengeli", "Hız Odaklı"],
    [
      ["KP",         "0.30", "0.20", "0.28", "0.35"],
      ["KD",         "0.45", "0.25", "0.32", "0.45"],
      ["KI",         "0.04", "0.02", "0.03", "0.05"],
      ["DERIV_CAP",  "150",  "60",   "80",   "130"],
      ["BASE_SPEED", "62",   "45",   "52",   "70"],
    ],
    [2000, 1480, 1480, 1480, 1920],
    [C.white, C.lightGray, C.white, C.lightGray, C.white],
  ),

  spacer(80),
  h2("10.2  Ortam Bağımlı Parametreler"),
  spacer(40),
  makeTable(
    ["Parametre", "Mevcut", "Karanlık", "Normal", "Parlak"],
    [
      ["CLAHE_CLIP_LIMIT",    "2.5",  "4.0",  "2.5",  "3.0"],
      ["MIN_LANE_SIGNAL",     "200",  "140",  "200",  "220"],
      ["LANE_CONTINUITY_RATIO","0.15","0.10", "0.15", "0.18"],
      ["LANE_MEMORY_FRAMES",  "25",   "30",   "20",   "15"],
    ],
    [2400, 1440, 1440, 1440, 1640],
  ),

  spacer(80),
  h2("10.3  İnce Ayar Parametreleri"),
  spacer(40),
  makeTable(
    ["Parametre", "Mevcut", "Not"],
    [
      ["K_SPEED",            "0.45", "Viraj hız düşüş oranı"],
      ["LANE_FAR_WEIGHT",    "0.60", "Keskin virajlı piste \u2192 artır"],
      ["LANE_NEAR_WEIGHT",   "0.40", "Düz piste \u2192 artır"],
      ["LANE_LOST_TURN_SEC", "3.5",  "Güvenlik için azalt"],
      ["LANE_LOST_TURN_BIAS","100",  "Sert dönüş \u2192 azalt"],
    ],
    [2600, 1400, 4360],
  ),

  spacer(200),
  hLine(),
  para([
    italic("Son Güncelleme: 2026-05-04  \u2014  ", 18),
    italic("Bağlantılı Dosyalar: config.py, controller.py, lane.py, motor.py", 18),
  ], { before: 80, after: 80 }),
];

// ─── Belge oluştur ──────────────────────────────────────────────────────────
const doc = new Document({
  styles: {
    default: {
      document: { run: { font: "Arial", size: 22 } },
    },
    paragraphStyles: [
      {
        id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run:       { size: 32, bold: true, font: "Arial", color: C.primary },
        paragraph: { spacing: { before: 300, after: 120 }, outlineLevel: 0 },
      },
      {
        id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run:       { size: 26, bold: true, font: "Arial", color: C.accent },
        paragraph: { spacing: { before: 240, after: 80 }, outlineLevel: 1 },
      },
      {
        id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run:       { size: 24, bold: true, font: "Arial", color: "333333" },
        paragraph: { spacing: { before: 180, after: 60 }, outlineLevel: 2 },
      },
    ],
  },
  numbering: { config: [] },
  sections: [{
    properties: {
      page: {
        size:   { width: 11906, height: 16838 },     // A4
        margin: { top: 1134, right: 1134, bottom: 1134, left: 1134 }, // ~2 cm
      },
    },
    headers: {
      default: new Header({
        children: [
          new Paragraph({
            alignment: AlignmentType.RIGHT,
            border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: C.accent, space: 4 } },
            children: [
              new TextRun({ text: "Otonom Araç \u2014 Parametre Ayar Rehberi", size: 18, font: "Arial", color: "777777" }),
            ],
          }),
        ],
      }),
    },
    footers: {
      default: new Footer({
        children: [
          new Paragraph({
            alignment: AlignmentType.CENTER,
            border: { top: { style: BorderStyle.SINGLE, size: 4, color: C.accent, space: 4 } },
            children: [
              new TextRun({ text: "Sayfa ", size: 18, font: "Arial", color: "777777" }),
              new TextRun({ children: [PageNumber.CURRENT], size: 18, font: "Arial", color: "777777" }),
              new TextRun({ text: " / ", size: 18, font: "Arial", color: "777777" }),
              new TextRun({ children: [PageNumber.TOTAL_PAGES], size: 18, font: "Arial", color: "777777" }),
            ],
          }),
        ],
      }),
    },
    children,
  }],
});

Packer.toBuffer(doc).then((buffer) => {
  fs.writeFileSync("AYAR_REHBERI_v2.docx", buffer);
  console.log("✅ AYAR_REHBERI_v2.docx oluşturuldu.");
}).catch((err) => {
  console.error("❌ Hata:", err);
  process.exit(1);
});
