# ASO Google Play — Mine Kart. Crash & Craft 3D

**Версия:** 1.0 · 03.12.2026
**Для:** Google Play Console → Grow → Store presence → Main store listing → Manage translations
**Охват:** 40 локалей, 3 волны запуска
**Название:** `Mine Kart. Crash & Craft 3D` — 27/30 символов, одинаковое во всех локалях
**Внутреннее имя проекта:** Block Kart 3D (`game.project`); сторе-имя — `Mine Kart. Crash & Craft 3D`

---

## 1. Как пользоваться файлом

- В каждом блоке — готовые **Title / Short / Full** для копирования в Play Console.
- `google_play_keywords.csv` — та же матрица для трекинга: `locale, language, wave, title, short_description, mid_keywords, low_keywords`; ключи через `;`.
- Для каждой локали — **6 среднечастотных** и **8 низкочастотных** ключей. Главные вписаны в short и первый абзац, остальные — в естественных словоформах по тексту; отдельного поля keywords в Google Play нет.
- Бренд `Mine Kart. Crash & Craft 3D` не переводим и не меняем. Локализуем только описание.
- Не добавляйте ключи списком в конец описания: это keyword stuffing и риск понижения.
- Название с точкой — как в бренде. Если в Play Console нужен вариант с двоеточием, согласуйте отдельно; по длине оба равны.
- Перед публикацией топ-12 покажите носителю (особенно `ja`, `ko`, `ar`, `he`, `th`, `vi`): сторе-текст должен читаться естественно, иначе падает конверсия.

## 2. Лимиты Google Play

| Поле | Лимит | Индексируется | Вес в поиске |
|---|---|---|---|
| Название | 30 | да | максимальный |
| Краткое описание | 80 | да | высокий |
| Полное описание | 4 000 | да | средний |
| Иконка / скриншоты / видео | — | нет | косвенно, через CTR и конверсию |

В Google Play **нет отдельного keyword-поля** (в отличие от App Store). Поэтому ключи должны естественно встречаться в названии, кратком и полном описании.

## 3. Как ранжирует Google Play

- **Релевантность:** точное вхождение фразы в title / short / full + совпадение языка и региона.
- **Поведение:** установки, D1/D7 retention, рейтинг, отзывы, удаления, краши/ANR, частота обновлений.
- **Плотность:** главный ключ 3–5 раз в полном описании, средние 2–3, низкочастотные 1–2. Естественные предложения, без переспама.
- **Первые ~160 символов** полного описания видны до «Читать далее» — там главный ключ и оффер.
- **Категория и теги:** Games → Racing; теги Racing, Arcade, Action, Single player — влияют на browse-выдачу и подборки.
- **Локализация:** не машинный перевод. Для Индии и части Азии оставляем английские игровые термины (`kart racing`, `3D`), потому что пользователи ищут и на английском.

Метаданные дают вход в выдачу, но стабильный органик держится на продукте: удержание, рейтинг, конверсия страницы.

## 4. Три уровня семантики

| Уровень | Пример (EN) | Задача |
|---|---|---|
| Высокочастотные | `car racing games`, `kart racing` | Общий контекст, высокая конкуренция; не основной таргет |
| Среднечастотные | `voxel kart racing`, `kart battle game`, `3D kart racer` | Реалистичный таргет; в title / short / full |
| Низкочастотные | `build a kart from blocks`, `racing game with weapons`, `boss race 1v1` | Быстрые победы и стабильный длинный хвост |

Стратегия: **title** = бренд (уже содержит `kart`, `crash`, `craft`, `3D`); **short** = 2–3 средних ключа + оффер; **full** = 5–8 средних + 10–15 низкочастотных, естественно.

> Частотность в списках — экспертная оценка по рынку, а не данные Google. Перед приоритизацией проверьте объём в AppTweak / Sensor Tower / AppFollow для нужной страны.

## 5. Волны запуска

| Волна | Локали | Зачем |
|---|---|---|
| **1 — 12** | en-US, ru-RU, pt-BR, es-419, id-ID, hi-IN, tr-TR, ja-JP, ko-KR, de-DE, fr-FR, vi-VN | Крупнейшие рынки по выручке и загрузкам + дефолтный английский |
| **2 — 14** | th-TH, it-IT, pl-PL, ar, fil-PH, ms-MY, zh-CN, zh-TW, uk-UA, nl-NL, ro-RO, cs-CZ, hu-HU, sv-SE | Сильные Tier-2, MENA и Азия |
| **3 — 14** | da-DK, nb-NO, fi-FI, el-GR, bg-BG, sr-RS, hr-HR, sk-SK, bn-IN, ta-IN, te-IN, mr-IN, he-IL, sw-KE | Длинный хвост с низкой конкуренцией |

Можно опубликовать все 40 сразу. Волны нужны для QA, замера и постепенного обновления, чтобы не менять всё одновременно.

> Коды локалей — ориентир. В Play Console выбирайте язык по названию (например, «Norwegian», «Filipino», «Chinese (Simplified)»).
>
> Резерв на 41–45: `ur` (Урду, Пакистан), `kk` (Казахский), `pa` (Пенджаби), `gu` (Гуджарати), `ml` (Малаялам). Добавлять после замера первых 40, чтобы не размывать QA.

## 6. Стоп-лист для метаданных

Не использовать:

- `Minecraft`, `Minecraft-style`, `Mario Kart`, `Mario`, `Roblox`, `Creeper`, `Ender`, `Redstone`, `Among Us`, `PUBG`, `GTA`, `Need for Speed`, `Forza`, `Hot Wheels`, `BeamNG`.
- «лучшая игра», «#1», «бесплатно» (если есть IAP), «без рекламы» (если реклама есть).
- «для детей» (если нет Designed for Families).
- «офлайн» (если игра требует сеть).
- Чужие описания, скриншоты, иконки.

Причина: риск отклонения, понижения или жалобы правообладателя. Voxel, block, kart, crash, craft — безопасные generic-термины.

## 7. Визуал, который влияет на органику

- **Иконка:** воксельный карт + элемент краша/блоков; 3 варианта на A/B.
- **Скриншоты (8):** сборка карта → гонка/краш → оружие → режимы → биомы → босс → кастомизация → финальный CTA. Текст на локали, 3–5 слов.
- **Текущие ассеты:** EN — ок (`MINE KART / CRASH & CRAFT 3D`); RU-скриншоты в `store_assets/google_play/ru` ещё с логотипом `BLOCK KART 3D` — перерендерить до публикации. Сейчас 6 скриншотов: добавить кастомизацию и финальный CTA.
- **Feature graphic 1024×500:** карт, трасса, логотип.
- **Видео 15–30 с:** build → crash → win.
- A/B через Store listing experiments; менять один элемент за раз.

## 8. Метрики и стабильный органик

Смотреть в Play Console:

- impressions → store listing visitors → installs → conversion rate;
- D1 / D7 / D30 retention, rating, crash/ANR;
- acquisition по странам.

Ориентиры для аркады: conversion +10% к базе, rating 4.3+, D1 35%+, D7 12%+. Это не гарантия, а цель.

Раз в 6–8 недель: обновлять тексты/скриншоты, проверять позиции по ключам через сторонние ASO-сервисы (AppTweak, Sensor Tower, AppFollow). Play Console не показывает поисковые запросы — используйте acquisition-отчёты по странам и сторонние трекеры.

Рейтинг-промпт — после 3-й победы или улучшения карта, не на первом запуске. Custom store listings — для топ-стран, если есть ресурсы на локальный арт.

## 9. Чеклист публикации

1. Play Console → Grow → Store presence → Main store listing → Manage translations → Add language.
2. Вставить title / short / full из блока; проверить счётчики символов.
3. Загрузить графику; текст на скриншотах должен совпадать с локалью.
4. Пройти Policy check: нет trademark, нет ложных обещаний, нет `free` / `offline`.
5. Опубликовать; через 7–14 дней снять базовые метрики.
6. Обновлять волнами; не менять всё одновременно.

---

## 10. Готовые листинги — 40 локалей

### 01 · English (US) · `en-US` · Wave 1

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Build, crash & craft your kart in fast 3D voxel races!
**Full:**

```text
Mine Kart. Crash & Craft 3D is a fast 3D voxel kart racing game where you build your own machine from blocks, smash rivals and race on tracks that break apart around you.

BUILD YOUR KART
Snap together a 9×7×13 voxel kart from wood, stone, obsidian, ice, TNT and slime. Pick a ready-made preset or design every block yourself. Armor adds weight — lose blocks in a crash and your kart gets lighter, faster and sharper to drive.

CRASH & BATTLE
Ram opponents, drift through corners and fire seven gadgets: instant walls, lava buckets, torpedoes, meteors, pickaxe drills and more. Break destructible walls, collapse bridges and open shortcuts across four biomes.

THREE WAYS TO RACE
• Crash Cup — 8 karts, 3 laps of pure arcade racing
• Voxel Derby — 6-kart battle on a collapsing arena floor
• Boss Duel — 1v1 against the Obsidian Bulldozer

Race through Tropical Atoll, Canyon Mine, Ice Peaks and Lava Caldera. Hit boost pads, chain drift turbo, land ramp tricks and climb the podium.

Easy touch controls and short races make Mine Kart perfect for a quick run. Download and start racing!
```

**Mid:** voxel kart racing; 3D kart racer; kart battle game; block kart builder; arcade racing 3D; crash racing game
**Low:** build a kart from blocks; racing game with weapons; destructible track racing; boss race 1v1; kart crafting game; smash rivals racing; voxel car battle; drift turbo racing
**Notes:** Базовая локаль. Все остальные локали наследуют её, если язык не задан.

---

### 02 · Russian · `ru-RU` · Wave 1

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Собери карт из блоков, круши соперников и побеждай на 3D-трассах!
**Full:**

```text
«Mine Kart. Crash & Craft 3D» — быстрые воксельные гонки с 3D-графикой, где вы собираете карт из блоков, тараните соперников и мчитесь по трассам, которые рушатся на глазах.

СОБЕРИ СВОЙ КАРТ
Соберите карт 9×7×13 из дерева, камня, обсидиана, льда, ТНТ и слизи. Возьмите готовый пресет или постройте каждый блок сами. Броня добавляет вес: потеряли блоки в аварии — карт стал легче, быстрее и резче в управлении.

КРУШИ И СРАЖАЙСЯ
Тараните соперников, входите в дрифт и применяйте 7 гаджетов: мгновенные стены, вёдра лавы, торпеды, метеориты, кирки-буры и другие. Ломайте стены, обрушивайте мосты и открывайте короткие пути на четырёх биомах.

ТРИ РЕЖИМА
• Crash Cup — 8 картов, 3 круга чистого аркада
• Voxel Derby — бой 6 картов на рушащейся арене
• Boss Duel — 1 на 1 против Obsidian Bulldozer

Тропический атолл, каньон-рудник, ледяные пики и лавовая кальдера ждут. Ловите бусты, копите дрифт-турбо, прыгайте с трамплинов и поднимайтесь на подиум.

Простое сенсорное управление и короткие заезды — идеально для быстрой игры. Скачайте и выходите на старт!
```

**Mid:** воксельные гонки; карт гонки 3D; картинг 3D; гонки с оружием; крафт машины; аркадные гонки
**Low:** собрать карт из блоков; гонки с разрушением; гонки с пушками; сделать машину из блоков; гонки против босса; дрифт гонки 3D; гонки на выживание; машинки из блоков
**Notes:** «Карт» может читаться как «карта»; в тексте контекст однозначный. Добавлены и «карт», и «картинг».

---

### 03 · Portuguese (Brazil) · `pt-BR` · Wave 1

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Monte um kart de blocos, destrua rivais e corra em pistas voxel 3D!
**Full:**

```text
Mine Kart. Crash & Craft 3D é um jogo de corrida de kart 3D em alta velocidade em que você monta seu próprio kart de blocos, destrói os rivais e corre em pistas que desabam ao seu redor.

MONTE SEU KART
Junte um kart voxel de 9×7×13 com madeira, pedra, obsidiana, gelo, TNT e slime. Escolha um modelo pronto ou desenhe cada bloco. A blindagem pesa: perca blocos em uma batida e seu kart fica mais leve, rápido e ágil.

BATA E DESTRUA
Bata nos adversários, faça drift nas curvas e use gadgets: paredes instantâneas, baldes de lava, torpedos, meteoros e brocas. Quebre muros, derrube pontes e abra atalhos em quatro biomas.

TRÊS MODOS
• Crash Cup — 8 karts, 3 voltas de corrida arcade
• Voxel Derby — batalha de 6 karts em uma arena que desmorona
• Boss Duel — 1 contra 1 contra o Obsidian Bulldozer

Corra pelo Atol Tropical, Mina do Cânion, Picos de Gelo e Caldeira de Lava. Pegue boosters, emende drift turbo, faça manobras nas rampas e suba ao pódio.

Controles de toque simples e corridas curtas fazem de Mine Kart o jogo ideal para uma partida rápida. Baixe e acelere!
```

**Mid:** corrida de kart; jogo de kart; corrida voxel; jogo de corrida 3D; corrida com batalha; construtor de kart
**Low:** montar kart com blocos; corrida destrutiva; corrida com armas; jogo de carro e tiro; corrida contra chefe; corrida arcade; drift 3D; carro de blocos
**Notes:** Для Португалии: `kart` → `karting`, `celular` → `telemóvel`, `tela` → `ecrã`. Текст в целом понятен и в pt-PT.

---

### 04 · Spanish (Latin America) · `es-419` · Wave 1

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** ¡Construye un kart de bloques, destroza rivales y corre en pistas voxel 3D!
**Full:**

```text
Mine Kart. Crash & Craft 3D es un juego de carreras de kart 3D de ritmo rápido donde construyes tu propio kart con bloques, destruyes a los rivales y corres en pistas que se desmoronan a tu alrededor.

CONSTRUYE TU KART
Arma un kart voxel de 9×7×13 con madera, piedra, obsidiana, hielo, TNT y slime. Elige un modelo listo o diseña cada bloque. La armadura pesa: pierde bloques en un choque y tu kart será más liviano, rápido y ágil.

CHOCA Y BATALLA
Embiste a los rivales, derrapa en las curvas y usa gadgets: muros instantáneos, cubetas de lava, torpedos, meteoros y taladros. Rompe muros, derriba puentes y abre atajos en cuatro biomas.

TRES MODOS
• Crash Cup — 8 karts, 3 vueltas de pura carrera arcade
• Voxel Derby — batalla de 6 karts en una arena que se derrumba
• Boss Duel — 1 contra 1 contra el Obsidian Bulldozer

Corre por el Atolón Tropical, la Mina del Cañón, los Picos de Hielo y la Caldera de Lava. Toma impulsores, encadena derrape turbo, salta rampas y sube al podio.

Controles táctiles simples y carreras cortas hacen que Mine Kart sea perfecto para una partida rápida. ¡Descarga y acelera!
```

**Mid:** carreras de kart; juego de kart; carreras voxel; juego de carreras 3D; carreras con combate; constructor de kart
**Low:** crear kart con bloques; carreras destructivas; carreras con armas; juego de autos y disparos; carrera contra jefe; carreras arcade; drift 3D; auto de bloques
**Notes:** Для es-ES: `liviano` → `ligero`, `cubetas` → `cubos`, `autos` → `coches`, `manejar` → `conducir`. Остальной текст совместим.

---

### 05 · Indonesian · `id-ID` · Wave 1

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Rakit kart dari blok, hancurkan lawan, dan menangi balapan voxel 3D!
**Full:**

```text
Mine Kart. Crash & Craft 3D adalah game balap kart 3D cepat di mana kamu merakit kart sendiri dari blok, menghancurkan lawan, dan balapan di lintasan yang runtuh di sekitarmu.

RAKIT KART-MU
Susun kart voxel 9×7×13 dari kayu, batu, obsidian, es, TNT, dan slime. Pilih preset siap pakai atau desain setiap blok. Armor menambah berat: kehilangan blok saat tabrakan membuat kart lebih ringan, cepat, dan lincah.

TABRAK & HANCURKAN
Tabrak lawan, drift di tikungan, dan pakai gadget: dinding instan, ember lava, torpedo, meteor, dan bor. Hancurkan dinding, runtuhkan jembatan, dan buka jalan pintas di empat bioma.

TIGA MODE BALAP
• Crash Cup — 8 kart, 3 lap balapan arcade
• Voxel Derby — battle 6 kart di arena yang runtuh
• Boss Duel — 1 lawan 1 melawan Obsidian Bulldozer

Balapan di Tropical Atoll, Canyon Mine, Ice Peaks, dan Lava Caldera. Ambil boost, rangkai drift turbo, lakukan trik di ramp, dan naik podium.

Kontrol sentuh simpel dan balapan singkat membuat Mine Kart cocok untuk main cepat. Unduh dan mulai balapan!
```

**Mid:** game balap kart; balap gokart; game balap 3D; balap mobil voxel; game balap perang; game bikin mobil
**Low:** bikin kart dari blok; balapan hancurkan lawan; balap dengan senjata; balap lawan bos; game balap arcade; balap mobil dari blok; drift 3D; game mobil blok
**Notes:** `kart` — не `kartu` (карточка). В запросах также ходят `gokart` и `balapan`.

---

### 06 · Hindi · `hi-IN` · Wave 1

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** ब्लॉक से कार्ट बनाएं, प्रतिद्वंद्वियों को तोड़ें और 3D वोक्सल रेस जीतें!
**Full:**

```text
Mine Kart. Crash & Craft 3D एक तेज़ 3D कार्ट रेसिंग गेम है जिसमें आप ब्लॉक से अपनी कार्ट बनाते हैं, प्रतिद्वंद्वियों को टक्कर मारते हैं और ऐसी ट्रैक पर दौड़ते हैं जो आपके चारों ओर टूटती रहती है।

अपनी कार्ट बनाएं
लकड़ी, पत्थर, ऑब्सीडियन, बर्फ, TNT और स्लाइम से 9×7×13 वोक्सल कार्ट बनाएं। तैयार प्रीसेट चुनें या हर ब्लॉक खुद डिज़ाइन करें। बख्तरबंद ब्लॉक वजन बढ़ाते हैं: टक्कर में ब्लॉक टूटने पर कार्ट हल्की, तेज़ और फुर्तीली हो जाती है।

टक्कर और युद्ध
प्रतिद्वंद्वियों को टक्कर मारें, मोड़ों पर ड्रिफ्ट करें और गैजेट चलाएं: तुरंत दीवार, लावा बाल्टी, टॉरपीडो, उल्का और ड्रिल। चार बायोम में दीवारें तोड़ें, पुल गिराएं और शॉर्टकट खोलें।

तीन रेस मोड
• Crash Cup — 8 कार्ट, 3 लैप की आर्केड रेस
• Voxel Derby — गिरते एरीना में 6 कार्ट की बैटल
• Boss Duel — Obsidian Bulldozer के खिलाफ 1v1

ट्रॉपिकल एटोल, कैनियन माइन, आइस पीक्स और लावा काल्डेरा पर दौड़ें। बूस्ट लें, ड्रिफ्ट टर्बो बनाएं, रैंप पर स्टंट करें और पोडियम तक पहुंचें।

आसान टच कंट्रोल और छोटी रेस — Mine Kart तुरंत खेलने के लिए परफेक्ट है। डाउनलोड करें और रेस शुरू करें!
```

**Mid:** कार्ट रेसिंग गेम; 3D रेसिंग गेम; गाड़ी बनाने वाला गेम; ब्लॉक गेम; कार बैटल गेम; आर्केड रेसिंग
**Low:** ब्लॉक से कार्ट बनाएं; रेसिंग में गाड़ियां तोड़ें; हथियार वाला रेसिंग गेम; बॉस से रेस; कार्ट बनाओ गेम; 3D गाड़ी वाला गेम; ब्लॉक कार रेस; मोबाइल कार्ट रेसिंग
**Notes:** Англоязычные запросы в Индии закрывает `en-US`-листинг; `hi-IN` — для хинди. `kart`, `3D`, `Crash Cup` понятны и остаются в тексте. Не добавлять «offline» без проверки.

---

### 07 · Turkish · `tr-TR` · Wave 1

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Bloklardan gokart yap, rakipleri parçala ve 3D voxel yarışlarında kazan!
**Full:**

```text
Mine Kart. Crash & Craft 3D, bloklardan kendi kartını yaptığın, rakipleri parçaladığın ve etrafında yıkılan pistlerde yarıştığın hızlı bir 3D kart yarışı oyunu.

KARTINI İNŞA ET
Ahşap, taş, obsidyen, buz, TNT ve slime ile 9×7×13 boyutunda bir voxel kart yap. Hazır bir şablon seç ya da her bloğu kendin tasarla. Zırh ağırlık katar: çarpışmada blok kaybedince kartın hafifler, hızlanır ve daha çevik olur.

ÇARP VE PARÇALA
Rakiplere çarp, virajlarda drift yap ve gadgetları kullan: anlık duvarlar, lav kovaları, torpidolar, meteorlar ve matkaplar. Duvarları kır, köprüleri çökert ve dört biyomda kestirmeler aç.

ÜÇ YARIŞ MODU
• Crash Cup — 8 kart, 3 tur saf arcade yarış
• Voxel Derby — çöken arenada 6 kartlık savaş
• Boss Duel — Obsidian Bulldozer'a karşı 1v1

Tropical Atoll, Canyon Mine, Ice Peaks ve Lava Caldera'da yarış. Boost pedlerini yakala, drift turboyu zincirle, rampalarda takla at ve podyuma çık.

Kolay dokunmatik kontroller ve kısa yarışlar Mine Kart'ı hızlı bir oyun için ideal yapar. İndir ve yarışa başla!
```

**Mid:** kart yarışı oyunu; 3D araba yarışı; blok araba oyunu; savaşlı yarış oyunu; araba yapma oyunu; gokart yarışı
**Low:** bloklardan kart yap; rakipleri parçala yarış; silahlı yarış oyunu; boss yarışı; arcade yarış oyunu; drift yarışı 3D; blok araba yarışı; gokart oyunu
**Notes:** `kart` в турецком также «карточка», поэтому в short добавлен `gokart`; в полном описании — `kart` по контексту. Оба варианта в ключах.

---

### 08 · Japanese · `ja-JP` · Wave 1

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** ブロックでカートを組み立て、ライバルを壊して3Dボクセルレースを制覇!
**Full:**

```text
「Mine Kart. Crash & Craft 3D」は、ブロックで自分だけのカートを組み立て、ライバルを破壊し、崩れていくコースを駆け抜ける爽快3Dカートレースゲームです。

カートを組み立てよう
木材、石、黒曜石、氷、TNT、スライムを使って9×7×13のボクセルカートを作成。プリセットを選ぶか、ブロック一つひとつを自分で設計できます。装甲は重量になるため、クラッシュでブロックを失うとカートは軽くなり、速く、機敏になります。

クラッシュ＆バトル
ライバルに体当たりし、コーナーでドリフトし、ガジェットを発動。即席の壁、溶岩バケツ、魚雷、隕石、ドリルで攻撃しよう。破壊可能な壁や橋を壊し、4つのバイオームでショートカットを開け。

3つのレースモード
• Crash Cup — 8台のカートで3周のアーケードレース
• Voxel Derby — 崩れるアリーナで6台のバトル
• Boss Duel — Obsidian Bulldozerとの1対1

トロピカル・アトール、キャニオン・マイン、アイス・ピークス、ラバ・カルデラを走ろう。ブーストパッド、ドリフトターボ、ランプトリックで頂点を目指せ。

簡単タッチ操作と短いレースで、ちょっとした時間にも最適。ダウンロードしてレースを始めよう！
```

**Mid:** カートレースゲーム; 3Dレースゲーム; ブロックカー; クラフトレース; バトルレース; 破壊レース
**Low:** ブロックでカートを作る; ライバルを壊すレース; 武器付きレースゲーム; ボスとの1対1レース; アーケードレース; ドリフトレース3D; ボクセルレース; 車を作るゲーム
**Notes:** В японском поиске также работают `レーシングゲーム` и английское `racing game`. Название бренда оставлено латиницей.

---

### 09 · Korean · `ko-KR` · Wave 1

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** 블록으로 카트를 만들고 라이벌을 부수며 3D 복셀 레이스를 정복하세요!
**Full:**

```text
《Mine Kart. Crash & Craft 3D》은 블록으로 나만의 카트를 만들고, 라이벌을 부수며, 무너지는 트랙을 질주하는 빠른 3D 카트 레이싱 게임입니다.

나만의 카트 만들기
목재, 돌, 흑요석, 얼음, TNT, 슬라임으로 9×7×13 복셀 카트를 조립하세요. 프리셋을 고르거나 블록 하나하나를 직접 디자인할 수 있습니다. 장갑은 무게를 더합니다. 충돌로 블록을 잃으면 카트가 가벼워져 더 빠르고 민첩해집니다.

충돌 & 배틀
라이벌을 들이받고, 코너에서 드리프트하며, 가젯을 사용하세요. 즉석 벽, 용암 양동이, 어뢰, 운석, 드릴로 공격할 수 있습니다. 부서지는 벽과 다리를 무너뜨리고 네 가지 바이옴에서 지름길을 여세요.

세 가지 레이스 모드
• Crash Cup — 8대의 카트, 3랩 아케이드 레이스
• Voxel Derby — 무너지는 아레나에서 6대의 배틀
• Boss Duel — Obsidian Bulldozer와 1대1

트로피컬 아톨, 캐니언 마인, 아이스 피크, 라바 칼데라를 달리세요. 부스트 패드, 드리프트 터보, 램프 트릭으로 포디움에 오르세요.

간단한 터치 조작과 짧은 레이스로 언제든 즐길 수 있습니다. 다운로드하고 레이스를 시작하세요!
```

**Mid:** 카트 레이싱 게임; 3D 레이싱 게임; 블록 카트; 크래프트 레이싱; 배틀 레이싱; 파괴 레이싱
**Low:** 블록으로 카트 만들기; 라이벌 부수는 레이스; 무기 레이싱 게임; 보스 1대1 레이스; 아케이드 레이싱; 드리프트 레이싱 3D; 복셀 레이싱; 자동차 만들기 게임
**Notes:** `카트` — основное слово; `카트레이싱` в части запросов пишется слитно, в тексте — с пробелом (`카트 레이싱`).

---

### 10 · German · `de-DE` · Wave 1

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Baue dein Block-Kart, zerstöre Rivalen und gewinne 3D-Voxel-Rennen!
**Full:**

```text
Mine Kart. Crash & Craft 3D ist ein schnelles 3D-Arcade-Kart-Rennspiel, in dem du dein eigenes Fahrzeug aus Blöcken baust, Rivalen zerstörst und auf Strecken fährst, die unter dir zusammenbrechen.

BAUE DEIN KART
Setze ein 9×7×13 großes Voxel-Kart aus Holz, Stein, Obsidian, Eis, TNT und Schleim zusammen. Wähle ein fertiges Preset oder gestalte jeden Block selbst. Panzerung kostet Gewicht: Verlierst du bei einem Crash Blöcke, wird dein Kart leichter, schneller und wendiger.

CRASH & KAMPF
Ramme Gegner, drifte durch Kurven und setze Gadgets ein: Sofortwände, Lavaeimer, Torpedos, Meteore und Bohrhämmer. Zerstöre Wände, bring Brücken zum Einsturz und öffne Abkürzungen in vier Biomen.

DREI RENNMODI
• Crash Cup — 8 Karts, 3 Runden reines Arcade-Rennen
• Voxel Derby — 6-Kart-Battle auf einer einstürzenden Arena
• Boss Duel — 1v1 gegen den Obsidian Bulldozer

Rase durch Tropical Atoll, Canyon Mine, Ice Peaks und Lava Caldera. Schnapp dir Boost-Pads, kette Drift-Turbo, zeig Rampen-Tricks und klettere aufs Podium.

Einfache Touch-Steuerung und kurze Rennen machen Mine Kart perfekt für eine schnelle Runde. Lade es herunter und starte!
```

**Mid:** Kart-Rennspiel; 3D-Rennspiel; Block-Kart; Auto-Bau-Spiel; Kampf-Rennen; Voxel-Rennen
**Low:** Kart aus Blöcken bauen; Rennen mit Zerstörung; Rennspiel mit Waffen; Boss-Rennen 1v1; Arcade-Rennspiel; Drift-Rennen 3D; Blockauto-Rennen; Kart-Baukasten
**Notes:** Сложные слова через дефис (`Kart-Rennspiel`, `Block-Kart`) помогают и читаемости, и точному вхождению.

---

### 11 · French · `fr-FR` · Wave 1

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Construis ton kart en blocs, écrase tes rivaux et gagne en 3D !
**Full:**

```text
Mine Kart. Crash & Craft 3D est un jeu de course de kart 3D rapide où tu construis ta propre machine en blocs, tu écrases tes rivaux et tu roules sur des pistes qui s'effondrent autour de toi.

CONSTRUIS TON KART
Assemble un kart voxel de 9×7×13 avec du bois, de la pierre, de l'obsidienne, de la glace, du TNT et du slime. Choisis un modèle prêt ou dessine chaque bloc. Le blindage pèse lourd : perds des blocs dans un crash et ton kart devient plus léger, plus rapide et plus vif.

FRAPPE ET COMBATS
Percute les adversaires, dérape dans les virages et utilise des gadgets : murs instantanés, seaux de lave, torpilles, météores et foreuses. Détruis les murs, fais tomber les ponts et ouvre des raccourcis dans quatre biomes.

TROIS MODES
• Crash Cup — 8 karts, 3 tours de course arcade
• Voxel Derby — bataille de 6 karts sur une arène qui s'effondre
• Boss Duel — 1 contre 1 face à l'Obsidian Bulldozer

Traverse Tropical Atoll, Canyon Mine, Ice Peaks et Lava Caldera. Attrape les boosters, enchaîne le drift turbo, fais des figures sur les rampes et monte sur le podium.

Des commandes tactiles simples et des courses courtes font de Mine Kart le jeu parfait pour une partie rapide. Télécharge et fonce !
```

**Mid:** jeu de course de kart; jeu de course 3D; kart en blocs; jeu de construction de voiture; course avec combat; course voxel
**Low:** construire un kart en blocs; course avec destruction; jeu de course avec armes; course contre un boss; jeu de course arcade; course drift 3D; voiture en blocs; kart builder
**Notes:** Во французском `kart` и `course` — основные термины. `Builder` понимают геймеры; оставлен как низкочастотный.

---

### 12 · Vietnamese · `vi-VN` · Wave 1

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Ghép kart từ khối, đập tan đối thủ và thắng những đường đua voxel 3D!
**Full:**

```text
Mine Kart. Crash & Craft 3D là game đua xe kart 3D tốc độ cao, nơi bạn tự chế tạo cỗ xe từ các khối, đập tan đối thủ và đua trên những đường đua sụp đổ ngay quanh mình.

CHẾ TẠO KART
Ghép một chiếc kart voxel 9×7×13 từ gỗ, đá, obsidian, băng, TNT và slime. Chọn mẫu có sẵn hoặc tự thiết kế từng khối. Giáp càng nhiều càng nặng: mất khối khi va chạm sẽ giúp xe nhẹ hơn, nhanh hơn và linh hoạt hơn.

ĐÂM VÀ CHIẾN ĐẤU
Tông đối thủ, drift qua khúc cua và dùng gadget: tường tức thời, xô dung nham, ngư lôi, thiên thạch và mũi khoan. Phá tường, làm sập cầu và mở đường tắt trên bốn vùng sinh thái.

BA CHẾ ĐỘ ĐUA
• Crash Cup — 8 kart, 3 vòng đua arcade
• Voxel Derby — 6 kart chiến đấu trên đấu trường sụp đổ
• Boss Duel — 1 đấu 1 với Obsidian Bulldozer

Đua qua Tropical Atoll, Canyon Mine, Ice Peaks và Lava Caldera. Nhặt boost, nối drift turbo, biểu diễn trên dốc và leo lên bục chiến thắng.

Điều khiển cảm ứng đơn giản và các chặng đua ngắn giúp Mine Kart hoàn hảo cho một ván nhanh. Tải ngay và vào cuộc đua!
```

**Mid:** game đua xe kart; game đua xe 3D; đua xe khối; game chế tạo xe; đua xe chiến đấu; đua xe voxel
**Low:** chế tạo kart từ khối; đua xe phá hủy đối thủ; game đua xe có vũ khí; đua xe với trùm; game đua xe arcade; đua xe drift 3D; xe đua từ khối; game lắp ráp xe
**Notes:** Вьетнамцы часто ищут без диакритики; Google нормализует. `đua xe` — главный термин, `kart` понятен.


### 13 · Thai · `th-TH` · Wave 2

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** ประกอบรถโกคาร์ทจากบล็อก ทุบคู่แข่ง และชนะสนามแข่ง voxel 3D!
**Full:**

```text
Mine Kart. Crash & Craft 3D คือเกมแข่งรถโกคาร์ท 3D สุดเร็วที่คุณประกอบรถจากบล็อก ชนคู่แข่ง และแข่งบนสนามที่พังทลายลงรอบตัว

สร้างรถของตัวเอง
ประกอบรถโกคาร์ท voxel ขนาด 9×7×13 จากไม้ หิน ออบซิเดียน น้ำแข็ง TNT และสไลม์ เลือกชุดสำเร็จรูปหรือออกแบบทุกบล็อกด้วยตัวเอง เกราะยิ่งหนายิ่งหนัก: ถ้าบล็อกแตกในการชน รถจะเบาขึ้น เร็วขึ้น และคล่องตัวขึ้น

ชนและต่อสู้
พุ่งชนคู่แข่ง ดริฟต์ในโค้ง และใช้แกดเจ็ต: กำแพงทันที ถังลาวา ตอร์ปิโด อุกกาบาต และสว่าน ทะลุกำแพง ทำสะพานถล่ม และเปิดทางลัดในสี่ไบโอม

สามโหมดแข่ง
• Crash Cup — 8 คัน 3 รอบ สไตล์อาร์เคด
• Voxel Derby — 6 คันต่อสู้ในอารีนาที่ถล่มลงมา
• Boss Duel — 1 ต่อ 1 กับ Obsidian Bulldozer

แข่งใน Tropical Atoll, Canyon Mine, Ice Peaks และ Lava Caldera เก็บบูสต์ ดริฟต์เทอร์โบ โชว์ทริกบนทางลาด และขึ้นโพเดียม

ควบคุมด้วยระบบสัมผัสง่าย ๆ และการแข่งสั้น ๆ ทำให้ Mine Kart เหมาะกับการเล่นเร็ว ๆ ดาวน์โหลดแล้วออกสตาร์ตเลย!
```

**Mid:** เกมแข่งรถโกคาร์ท; เกมแข่งรถ 3D; แข่งรถบล็อก; เกมสร้างรถ; แข่งรถต่อสู้; แข่งรถ voxel
**Low:** สร้างโกคาร์ทจากบล็อก; แข่งรถทำลายคู่แข่ง; เกมแข่งรถมีอาวุธ; แข่งรถกับบอส; เกมแข่งรถอาร์เคด; แข่งรถดริฟต์ 3D; รถแข่งจากบล็อก; เกมประกอบรถ
**Notes:** `โกคาร์ท` — go-kart; `การ์ต` не использовать, это «мультик».

---

### 14 · Italian · `it-IT` · Wave 2

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Costruisci un kart a blocchi, distruggi i rivali e vinci gare voxel 3D!
**Full:**

```text
Mine Kart. Crash & Craft 3D è un frenetico gioco di corse di kart 3D in cui costruisci il tuo mezzo a blocchi, distruggi i rivali e corri su piste che crollano intorno a te.

COSTRUISCI IL TUO KART
Monta un kart voxel 9×7×13 con legno, pietra, ossidiana, ghiaccio, TNT e slime. Scegli un preset pronto o progetta ogni blocco. La corazza pesa: se perdi blocchi in un incidente, il kart diventa più leggero, veloce e agile.

SCHIANTA E COMBATTI
Sperona gli avversari, derapa in curva e usa i gadget: muri istantanei, secchi di lava, siluri, meteore e trivelle. Distruggi muri, fai crollare ponti e apri scorciatoie in quattro biomi.

TRE MODALITÀ
• Crash Cup — 8 kart, 3 giri di pura corsa arcade
• Voxel Derby — battaglia di 6 kart su un'arena che crolla
• Boss Duel — 1 contro 1 contro l'Obsidian Bulldozer

Corri a Tropical Atoll, Canyon Mine, Ice Peaks e Lava Caldera. Prendi i booster, incatena il drift turbo, fai acrobazie sulle rampe e sali sul podio.

Controlli touch semplici e gare brevi rendono Mine Kart perfetto per una partita veloce. Scaricalo e parti!
```

**Mid:** gioco di corse kart; gioco di corse 3D; kart di blocchi; gioco costruisci auto; corse con battaglia; corse voxel
**Low:** costruisci un kart con i blocchi; corse con distruzione; gioco di corse con armi; corsa contro il boss; gioco di corse arcade; corse drift 3D; auto di blocchi; kart builder
**Notes:** `kart` и `corse` — основные; `gommone`/`karting` как синоним в low.

---

### 15 · Polish · `pl-PL` · Wave 2

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Zbuduj kart z bloków, rozbij rywali i wygrywaj wyścigi voxel 3D!
**Full:**

```text
Mine Kart. Crash & Craft 3D to szybkie, arcadowe wyścigi kart 3D, w których budujesz własną maszynę z bloków, rozbijasz rywali i ścigasz się po trasach rozpadających się wokół ciebie.

ZBUDUJ SWÓJ KART
Złóż kart voxel 9×7×13 z drewna, kamienia, obsydianu, lodu, TNT i slime'u. Wybierz gotowy preset albo zaprojektuj każdy blok sam. Pancerz waży: tracąc bloki w kraksie, kart staje się lżejszy, szybszy i zwrotniejszy.

ROZBIJAJ I WALCZ
Taranuj rywali, driftuj w zakrętach i używaj gadżetów: natychmiastowych ścian, wiader lawy, torped, meteorytów i wiertel. Niszcz ściany, zawalaj mosty i otwieraj skróty w czterech biomach.

TRZY TRYBY
• Crash Cup — 8 kartów, 3 okrążenia czystej arkadówki
• Voxel Derby — bitwa 6 kartów na zapadającej się arenie
• Boss Duel — 1 na 1 z Obsidian Bulldozerem

Ścigaj się przez Tropical Atoll, Canyon Mine, Ice Peaks i Lava Caldera. Łap boosty, łącz drift turbo, rób triki na rampach i wchodź na podium.

Proste sterowanie dotykowe i krótkie wyścigi sprawiają, że Mine Kart idealnie nadaje się na szybką rundkę. Pobierz i startuj!
```

**Mid:** gra wyścigowa kart; gra wyścigowa 3D; kart z bloków; gra budowanie auta; wyścigi z walką; wyścigi voxel
**Low:** zbuduj kart z bloków; wyścigi z niszczeniem; gra wyścigowa z bronią; wyścig z bossem; gra wyścigowa arcade; wyścigi drift 3D; auto z bloków; budowniczy kartów
**Notes:** `kart` не `karta` (карточка). `wyścigi` — основной термин.

---

### 16 · Arabic · `ar` · Wave 2

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** ابنِ كارت من المكعبات، حطّم المنافسين وافز بسباقات فوكسل 3D!
**Full:**

```text
Mine Kart. Crash & Craft 3D لعبة سباق كارت ثلاثية الأبعاد سريعة، تبني فيها مركبتك من المكعبات، تحطم المنافسين وتتسابق على مسارات تنهار من حولك.

ابنِ الكارت الخاص بك
جمّع كارت فوكسل بحجم 9×7×13 من الخشب والحجر والأوبسيديان والجليد وTNT والسلايم. اختر نموذجًا جاهزًا أو صمّم كل مكعب بنفسك. الدروع تضيف وزنًا: عندما تفقد مكعبات في الاصطدام يصبح الكارت أخف وأسرع وأكثر رشاقة.

اصطدم وقاتل
اضرب المنافسين، انزلق في المنعطفات واستخدم الأدوات: جدران فورية، دلاء حمم، طوربيدات، شهب ومثاقب. حطّم الجدران، أسقط الجسور وافتح طرقًا مختصرة في أربع بيئات.

ثلاثة أوضاع للسباق
• Crash Cup — 8 كارتات و3 لفات سباق أركيد
• Voxel Derby — معركة 6 كارتات في ساحة تنهار
• Boss Duel — واحد ضد واحد أمام Obsidian Bulldozer

تسابق في Tropical Atoll وCanyon Mine وIce Peaks وLava Caldera. التقط المعززات، واصل الدريفت، ونفّذ حيلًا على المنحدرات واصعد إلى المنصة.

تحكم لمسي بسيط وسباقات قصيرة تجعل Mine Kart مثالية للعب السريع. حمّلها وابدأ السباق!
```

**Mid:** لعبة سباق كارت; لعبة سباق سيارات 3D; سباق مكعبات; لعبة بناء سيارة; سباق قتالي; سباق فوكسل
**Low:** بناء كارت من المكعبات; سباق تدمير المنافسين; لعبة سباق مع أسلحة; سباق ضد الزعيم; لعبة سباق أركيد; سباق دريفت 3D; سيارة من مكعبات; لعبة تجميع سيارة
**Notes:** MSA понятен во всех странах. Для Саудовской Аравии/ОАЭ можно добавить в low `هجولة` (дрифт/трюки) — проверить через A/B.

---

### 17 · Filipino · `fil-PH` · Wave 2

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Bumuo ng block kart, durugin ang kalaban, at manalo sa 3D voxel race!
**Full:**

```text
Mine Kart. Crash & Craft 3D ay isang mabilis na 3D kart racing game kung saan ikaw ang gumagawa ng sariling kart mula sa mga bloke, dumudurog ng kalaban, at sumasabak sa mga track na gumuguho sa paligid mo.

BUUIN ANG KART
Magbuo ng 9×7×13 na voxel kart mula sa kahoy, bato, obsidian, yelo, TNT at slime. Pumili ng ready-made preset o idisenyo ang bawat bloke. Mas mabigat ang armor: kapag nawalan ka ng bloke sa banggaan, gagaan, bibilis at laliksi ang kart mo.

BANGAAN AT LABANAN
Banggain ang kalaban, mag-drift sa kurbada at gumamit ng gadgets: instant walls, lava bucket, torpedo, meteor at drill. Basagin ang mga pader, gibain ang tulay at magbukas ng shortcut sa apat na biome.

TATLONG MODE
• Crash Cup — 8 kart, 3 lap na arcade race
• Voxel Derby — 6-kart battle sa gumuguhong arena
• Boss Duel — 1v1 laban sa Obsidian Bulldozer

Magkarera sa Tropical Atoll, Canyon Mine, Ice Peaks at Lava Caldera. Kunin ang boost, i-chain ang drift turbo, gawin ang ramp tricks at umakyat sa podium.

Simple ang touch controls at maikli ang mga karera — perpekto ang Mine Kart para sa mabilisang laro. I-download at magsimulang magkarera!
```

**Mid:** kart racing game; 3D racing game; block kart game; car building game; battle racing game; voxel racing
**Low:** build a kart from blocks; smash rivals race game; racing game with weapons; boss race 1v1; arcade racing game; drift racing 3D; karera ng kart; pagbuo ng kart
**Notes:** Филиппинцы ищут в основном по-английски; тагальские фразы — для локальной релевантности. Оба варианта в ключах.

---

### 18 · Malay · `ms-MY` · Wave 2

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Bina kart daripada blok, hancurkan lawan dan menangi lumba voxel 3D!
**Full:**

```text
Mine Kart. Crash & Craft 3D ialah permainan perlumbaan kart 3D pantas di mana anda membina kart sendiri daripada blok, menghancurkan lawan dan berlumba di trek yang runtuh di sekeliling anda.

BINA KART ANDA
Cantumkan kart voxel 9×7×13 daripada kayu, batu, obsidian, ais, TNT dan slime. Pilih preset sedia ada atau reka setiap blok sendiri. Perisai menambah berat: hilang blok dalam perlanggaran dan kart anda jadi lebih ringan, pantas dan lincah.

LANGAR & BERTEMPUR
Langgar lawan, drift di selekoh dan guna gadget: dinding segera, baldi lava, torpedo, meteor dan gerudi. Pecahkan dinding, runtuhkan jambatan dan buka jalan pintas di empat bioma.

TIGA MOD PERLUMBAAN
• Crash Cup — 8 kart, 3 pusingan perlumbaan arcade
• Voxel Derby — pertempuran 6 kart di arena yang runtuh
• Boss Duel — 1 lawan 1 menentang Obsidian Bulldozer

Berlumba di Tropical Atoll, Canyon Mine, Ice Peaks dan Lava Caldera. Raih boost, sambung drift turbo, lakukan aksi di tanjakan dan naik ke podium.

Kawalan sentuh mudah dan perlumbaan pendek menjadikan Mine Kart sesuai untuk permainan pantas. Muat turun dan mula berlumba!
```

**Mid:** permainan perlumbaan kart; permainan perlumbaan 3D; kart blok; permainan bina kereta; perlumbaan pertempuran; perlumbaan voxel
**Low:** bina kart daripada blok; perlumbaan hancurkan lawan; permainan perlumbaan bersenjata; perlumbaan lawan bos; permainan perlumbaan arcade; perlumbaan drift 3D; kereta daripada blok; permainan lumba kart
**Notes:** Малайзийцы часто ищут по-английски; малайские фразы + English terms в тексте.

---

### 19 · Chinese (Simplified) · `zh-CN` · Wave 2

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** 用方块组装卡丁车，撞毁对手，赢下3D体素赛车！
**Full:**

```text
《Mine Kart. Crash & Craft 3D》是一款快节奏的3D卡丁车竞速游戏。你可以用方块亲手组装赛车，撞毁对手，在随时崩塌的赛道上飞驰。

组装你的卡丁车
用木材、石头、黑曜石、冰块、TNT和史莱姆拼出9×7×13的体素卡丁车。选择现成预设，或逐个方块自由设计。装甲会增加重量：碰撞中掉块后，赛车会更轻、更快、更灵活。

撞击与战斗
冲撞对手，在弯道漂移，释放道具：即时墙壁、岩浆桶、鱼雷、陨石和钻头。在四种地形中砸开墙壁、弄塌桥梁、发现捷径。

三种竞速模式
• Crash Cup — 8辆卡丁车，3圈街机竞速
• Voxel Derby — 6辆卡丁车在崩塌竞技场混战
• Boss Duel — 与Obsidian Bulldozer一对一

在热带环礁、峡谷矿场、冰封山峰和熔岩火山口竞速。吃加速带、连漂移涡轮、在坡道耍特技，冲上领奖台。

简单的触屏操作和短局竞速，让Mine Kart适合随时来一局。立即下载，开始比赛！
```

**Mid:** 卡丁车赛车游戏; 3D赛车游戏; 方块赛车; 建造赛车游戏; 战斗赛车; 体素赛车
**Low:** 用方块造卡丁车; 撞毁对手的赛车游戏; 带武器的赛车游戏; boss对战赛车; 街机赛车游戏; 3D漂移赛车; 方块赛车游戏; 赛车建造
**Notes:** Google Play недоступен в материковом Китае; локаль работает на диаспору, Сингапур и Малайзию. Не использовать `我的世界` (Minecraft).

---

### 20 · Chinese (Traditional) · `zh-TW` · Wave 2

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** 用方塊組裝卡丁車，撞毀對手，贏得3D方塊賽車！
**Full:**

```text
《Mine Kart. Crash & Craft 3D》是一款節奏明快的3D卡丁車競速遊戲。你可以用方塊親手組裝賽車，撞毀對手，在隨時崩塌的賽道上飛馳。

組裝你的卡丁車
用木材、石頭、黑曜石、冰塊、TNT和史萊姆拼出9×7×13的體素卡丁車。選擇現成預設，或逐個方塊自由設計。裝甲會增加重量：碰撞中掉塊後，賽車會更輕、更快、更靈活。

撞擊與戰鬥
衝撞對手，在彎道漂移，釋放道具：即時牆壁、岩漿桶、魚雷、隕石和鑽頭。在四種地形中砸開牆壁、弄塌橋樑、發現捷徑。

三種競速模式
• Crash Cup — 8輛卡丁車，3圈街機競速
• Voxel Derby — 6輛卡丁車在崩塌競技場混戰
• Boss Duel — 與Obsidian Bulldozer一對一

在熱帶環礁、峽谷礦場、冰封山峰和熔岩火山口競速。吃加速帶、連漂移渦輪、在坡道耍特技，衝上頒獎台。

簡單的觸屏操作和短局競速，讓Mine Kart適合隨時來一局。立即下載，開始比賽！
```

**Mid:** 卡丁車賽車遊戲; 3D賽車遊戲; 方塊賽車; 建造賽車遊戲; 戰鬥賽車; 體素賽車
**Low:** 用方塊造卡丁車; 撞毀對手的賽車遊戲; 帶武器的賽車遊戲; boss對戰賽車; 街機賽車遊戲; 3D漂移賽車; 方塊賽車遊戲; 賽車建造
**Notes:** Тайвань, Гонконг, Макао. Традиционные иероглифы; не смешивать с упрощёнными.

---

### 21 · Ukrainian · `uk-UA` · Wave 2

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Збери карт із блоків, трощи суперників і перемагай на 3D-трасах!
**Full:**

```text
Mine Kart. Crash & Craft 3D — швидкі 3D-аркадні гонки, де ви збираєте власний карт із блоків, трощите суперників і мчите трасами, що руйнуються навколо.

ЗБЕРИ СВІЙ КАРТ
Складіть карт 9×7×13 із дерева, каменю, обсидіану, льоду, ТНТ і слизу. Візьміть готовий пресет або спроєктуйте кожен блок самі. Броня додає ваги: втратили блоки в аварії — карт став легшим, швидшим і жвавішим.

ТРОЩИ Й БИЙСЯ
Таранте суперників, заходьте в дрифт і застосовуйте гаджети: миттєві стіни, відра лави, торпеди, метеорити й свердла. Ламайте стіни, обвалюйте мости та відкривайте короткі шляхи на чотирьох біомах.

ТРИ РЕЖИМИ
• Crash Cup — 8 картів, 3 кола чистого аркаду
• Voxel Derby — бій 6 картів на арені, що руйнується
• Boss Duel — 1 на 1 проти Obsidian Bulldozer

Тропічний атол, каньйон-шахта, крижані піки та лавова кальдера чекають. Ловіть бусти, накопичуйте дрифт-турбо, стрибайте з трамплінів і піднімайтеся на п'єдестал.

Просте сенсорне керування та короткі заїзди — ідеально для швидкої гри. Завантажте і стартуйте!
```

**Mid:** карт гонки 3D; гонки зі зброєю; гра машинки; крафт машини; воксельні гонки; аркадні гонки
**Low:** зібрати карт з блоків; гонки з руйнуванням; гонки з гарматами; гонки проти боса; дрифт гонки 3D; гонки на виживання; машинки з блоків; карт із блоків
**Notes:** Только украинская лексика, без русизмов (`гонки`, `машинки`, `крафт` — ок).

---

### 22 · Dutch · `nl-NL` · Wave 2

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Bouw een blokkenkart, sloop rivalen en win 3D voxelraces!
**Full:**

```text
Mine Kart. Crash & Craft 3D is een snelle 3D arcade kartracer waarin je je eigen kart uit blokken bouwt, rivalen verplettert en racet op banen die om je heen instorten.

BOUW JE KART
Zet een 9×7×13 voxel-kart in elkaar met hout, steen, obsidiaan, ijs, TNT en slijm. Kies een kant-en-klaar preset of ontwerp elk blok zelf. Pantser kost gewicht: verlies je blokken in een crash, dan wordt je kart lichter, sneller en wendbaarder.

CRASH & VECHT
Ram tegenstanders, drift door bochten en gebruik gadgets: directe muren, lavemmers, torpedo's, meteoren en boorhamers. Breek muren, laat bruggen instorten en open shortcuts in vier biomen.

DRIE RACEMODI
• Crash Cup — 8 karts, 3 ronden pure arcaderace
• Voxel Derby — 6-kartgevecht in een instortende arena
• Boss Duel — 1 tegen 1 tegen de Obsidian Bulldozer

Race door Tropical Atoll, Canyon Mine, Ice Peaks en Lava Caldera. Pak boosts, koppel drift-turbo, maak ramptrucs en klim op het podium.

Eenvoudige touchbediening en korte races maken Mine Kart perfect voor een snelle pot. Download en racen maar!
```

**Mid:** kart race spel; 3D race spel; blokken kart; auto bouw spel; race gevecht; voxel racen
**Low:** kart bouwen van blokken; racen met vernietiging; race spel met wapens; baas race 1v1; arcade race spel; drift racen 3D; auto van blokken; kart bouwer
**Notes:** `racen` и `kart` — основные. `baas` — разговорный «босс», понятен.

---

### 23 · Romanian · `ro-RO` · Wave 2

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Construiește un kart din blocuri, distruge rivalii și câștigă curse voxel 3D!
**Full:**

```text
Mine Kart. Crash & Craft 3D este un joc de curse de kart 3D rapid, în care îți construiești propriul vehicul din blocuri, distrugi rivalii și alergi pe piste care se prăbușesc în jurul tău.

CONSTRUIEȘTE-ȚI KARTUL
Asamblează un kart voxel de 9×7×13 din lemn, piatră, obsidian, gheață, TNT și slime. Alege un preset gata făcut sau proiectează fiecare bloc. Armura cântărește: pierzi blocuri într-o coliziune și kartul devine mai ușor, mai rapid și mai agil.

LOVEȘTE ȘI LUPTĂ
Izbește adversarii, derapează în viraje și folosește gadgeturi: pereți instant, găleți de lavă, torpile, meteoriți și burghie. Sparge pereți, prăbușește poduri și deschide scurtături în patru biomuri.

TREI MODURI
• Crash Cup — 8 karturi, 3 tururi de curse arcade
• Voxel Derby — bătălie cu 6 karturi pe o arenă care se prăbușește
• Boss Duel — 1 la 1 cu Obsidian Bulldozer

Aleargă prin Tropical Atoll, Canyon Mine, Ice Peaks și Lava Caldera. Prinde boosturi, înlănțuie drift turbo, fă trick-uri pe rampe și urcă pe podium.

Comenzi tactile simple și curse scurte fac Mine Kart perfect pentru o rundă rapidă. Descarcă și pornește la drum!
```

**Mid:** joc curse kart; joc curse 3D; kart din blocuri; joc construiește mașina; curse cu luptă; curse voxel
**Low:** construiește un kart din blocuri; curse cu distrugere; joc curse cu arme; cursă cu boss; joc curse arcade; curse drift 3D; mașină din blocuri; constructor de kart
**Notes:** `kart` и `curse` — основные; `mașină` — для авто-запросов.

---

### 24 · Czech · `cs-CZ` · Wave 2

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Postav motokáru z bloků, nič soupeře a vyhraj 3D voxelové závody!
**Full:**

```text
Mine Kart. Crash & Craft 3D je rychlá 3D arkádová závodní hra, ve které si stavíš vlastní motokáru z bloků, ničíš soupeře a závodíš na tratích, které se kolem tebe rozpadají.

POSTAV SI MOTOKÁRU
Sestav voxelovou motokáru 9×7×13 ze dřeva, kamene, obsidiánu, ledu, TNT a slizu. Vyber si hotový preset, nebo navrhni každý blok sám. Pancíř váží: když v nárazu ztratíš bloky, tvoje motokára bude lehčí, rychlejší a obratnější.

NARÁŽEJ A BOJUJ
Taranuj soupeře, driftuj v zatáčkách a používej gadgety: okamžité zdi, kbelíky lávy, torpéda, meteority a vrtačky. Nič zdi, bourej mosty a objevuj zkratky ve čtyřech biomech.

TŘI REŽIMY
• Crash Cup — 8 motokár, 3 kola čisté arkády
• Voxel Derby — bitva 6 motokár v rozpadající se aréně
• Boss Duel — 1 na 1 proti Obsidian Bulldozer

Závodi v Tropical Atoll, Canyon Mine, Ice Peaks a Lava Caldera. Sbírej boosty, řetěz drift turbo, předváděj triky na rampách a vylez na pódium.

Jednoduché dotykové ovládání a krátké závody dělají z Mine Kart ideální hru na rychlou jízdu. Stáhni a startuj!
```

**Mid:** kartová závodní hra; 3D závodní hra; motokára z bloků; hra stavění auta; závody s bitvou; voxel závody
**Low:** postav motokáru z bloků; závody s ničením; závodní hra se zbraněmi; závod s bossem; arkádová závodní hra; drift závody 3D; auto z bloků; stavitel motokár
**Notes:** `motokára` — точный чешский термин для go-kart; `karta` — карточка, не использовать.

---

### 25 · Hungarian · `hu-HU` · Wave 2

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Építs blokk-kartot, zúzd szét a riválisokat és nyerj 3D voxel versenyeken!
**Full:**

```text
Mine Kart. Crash & Craft 3D egy gyors 3D arkád kart versenyjáték, amelyben saját kart építesz blokkokból, szétzúzod a riválisokat, és olyan pályákon száguldasz, amelyek körülötted omlanak össze.

ÉPÍTSD MEG A KARTOD
Rakj össze egy 9×7×13-as voxel kartot fából, kőből, obszidiánból, jégből, TNT-ből és slime-ból. Válassz kész preset-et, vagy tervezd meg minden blokkot magad. A páncél súlyt ad: ha ütközésben blokkokat veszítesz, a kart könnyebb, gyorsabb és fürgébb lesz.

ÜTKÖZZ ÉS HARCOLJ
Rohanj neki az ellenfeleknek, driftelj a kanyarokban, és használj kütyüket: azonnali falak, lávás vödrök, torpedók, meteorok és fúrók. Törd át a falakat, omlaszd le a hidakat, és nyiss rövidebb utakat négy biomban.

HÁROM VERSENYMÓD
• Crash Cup — 8 kart, 3 kör tiszta arkád verseny
• Voxel Derby — 6 kartos csata egy omladozó arénában
• Boss Duel — 1v1 az Obsidian Bulldozer ellen

Versenyzz a Tropical Atoll, Canyon Mine, Ice Peaks és Lava Caldera pályákon. Kapd el a boostokat, láncold a drift turbót, ugorj a rámpákról, és állj fel a dobogóra.

Egyszerű érintéses irányítás és rövid versenyek: a Mine Kart tökéletes egy gyors játékra. Töltsd le, és indulj!
```

**Mid:** kart verseny játék; 3D verseny játék; blokk kart; autó építő játék; verseny csatával; voxel verseny
**Low:** kart építése blokkokból; verseny pusztítással; fegyveres verseny játék; verseny a főnök ellen; arcade verseny játék; drift verseny 3D; autó blokkokból; kart építő
**Notes:** `kart`, не `kár` (ущерб). `verseny` — гонка; `autó` — машина.

---

### 26 · Swedish · `sv-SE` · Wave 2

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Bygg en blockkart, krascha rivaler och vinn 3D-voxeltävlingar!
**Full:**

```text
Mine Kart. Crash & Craft 3D är ett snabbt 3D-arkadracing med gokart där du bygger din egen bil av block, krossar rivaler och kör på banor som rasar runt dig.

BYGG DIN GOKART
Sätt ihop en 9×7×13 voxelgokart av trä, sten, obsidian, is, TNT och slime. Välj en färdig förinställning eller designa varje block själv. Pansar väger: tappar du block i en krasch blir gokarten lättare, snabbare och smidigare.

KRASCHA & SLÅSS
Ramma motståndare, drifta genom kurvor och använd prylar: direkta väggar, lavahinkar, torpeder, meteorer och borrar. Krossa väggar, få broar att rasa och öppna genvägar i fyra biomer.

TRE RACELÄGEN
• Crash Cup — 8 gokartar, 3 varv ren arkadracing
• Voxel Derby — 6-gokartbattle i en rasande arena
• Boss Duel — 1 mot 1 mot Obsidian Bulldozer

Tävla i Tropical Atoll, Canyon Mine, Ice Peaks och Lava Caldera. Ta boostar, kedja drift-turbo, gör ramp-tricks och klättra upp på podiet.

Enkla pekkontroller och korta lopp gör Mine Kart perfekt för en snabb match. Ladda ner och kör!
```

**Mid:** gokart racing spel; 3D racing spel; blockgokart; bilbyggarspel; racing med strid; voxel racing
**Low:** bygg en gokart av block; racing med förstörelse; racingspel med vapen; bossrace 1v1; arkadracingspel; drift racing 3D; bil av block; gokart byggare
**Notes:** `gokart` — точнее, чем `kart`; `racing` понимают и ищут на английском.


### 27 · Danish · `da-DK` · Wave 3

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Byg en blokkart, smadr rivaler og vind 3D-voxelløb!
**Full:**

```text
Mine Kart. Crash & Craft 3D er et hurtigt 3D-arcade gokartløb, hvor du bygger din egen bil af blokke, smadrer rivaler og kører på baner, der styrter sammen omkring dig.

BYG DIN GOKART
Saml en 9×7×13 voxel-gokart af træ, sten, obsidian, is, TNT og slime. Vælg en færdig preset, eller design hver blok selv. Panser vejer: mister du blokke i et crash, bliver gokarten lettere, hurtigere og mere smidig.

CRASH & KÆMP
Ram modstandere, drift i svingene og brug gadgets: øjeblikkelige vægge, lavaspande, torpedoer, meteorer og bor. Smadr vægge, få broer til at styrte sammen, og åbn genveje i fire biomer.

TRE LØBSMODI
• Crash Cup — 8 gokarts, 3 omgange ren arcade
• Voxel Derby — 6-gokart-battle i en arena, der styrter sammen
• Boss Duel — 1 mod 1 mod Obsidian Bulldozer

Kør i Tropical Atoll, Canyon Mine, Ice Peaks og Lava Caldera. Tag boosts, kæd drift-turbo, lav ramp-tricks og klatre op på podiet.

Enkle trykkontroller og korte løb gør Mine Kart perfekt til en hurtig kamp. Download og kør!
```

**Mid:** gokart racerspil; 3D racerspil; blokgokart; bilbygningsspil; race med kamp; voxel race
**Low:** byg en gokart af blokke; race med ødelæggelse; racerspil med våben; bossrace 1v1; arkade racerspil; drift race 3D; bil af blokke; gokart bygger
**Notes:** `gokart` — основной термин; `kart` понимают, но в датском чаще `gokart`.

---

### 28 · Norwegian · `nb-NO` · Wave 3

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Bygg en blokkart, knus rivaler og vinn 3D-voxelløp!
**Full:**

```text
Mine Kart. Crash & Craft 3D er et raskt 3D-arkadeløp med gokart der du bygger din egen bil av blokker, knuser rivaler og kjører på baner som raser sammen rundt deg.

BYGG DIN GOKART
Sett sammen en 9×7×13 voxel-gokart av tre, stein, obsidian, is, TNT og slime. Velg en ferdig preset, eller design hver blokk selv. Pansring veier: mister du blokker i en krasj, blir gokarten lettere, raskere og mer smidig.

KRASJ & KAMP
Ramm motstandere, drift i svingene og bruk gadgets: øyeblikkelige vegger, lavabøtter, torpedoer, meteorer og bor. Knus vegger, få broer til å rase, og åpne snarveier i fire biomer.

TRE LØPSMODUSER
• Crash Cup — 8 gokarter, 3 runder ren arkade
• Voxel Derby — 6-gokart-battle i en arena som raser sammen
• Boss Duel — 1 mot 1 mot Obsidian Bulldozer

Kjør i Tropical Atoll, Canyon Mine, Ice Peaks og Lava Caldera. Ta boosts, kjede drift-turbo, gjør ramp-tricks og klatre opp på podiet.

Enkle berøringskontroller og korte løp gjør Mine Kart perfekt for en rask kamp. Last ned og kjør!
```

**Mid:** gokart racingspill; 3D racingspill; blokkgokart; bilbyggerspill; racing med kamp; voxel racing
**Low:** bygg en gokart av blokker; racing med ødeleggelse; racingspill med våpen; bossrace 1v1; arkade racingspill; drift racing 3D; bil av blokker; gokart bygger
**Notes:** Bokmål. В Play Console — «Norwegian». `løp` — заезд, `racing` — англицизм, который ищут.

---

### 29 · Finnish · `fi-FI` · Wave 3

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Rakenna blokkikartti, murskaa kilpailijat ja voita 3D-voxelkilpailut!
**Full:**

```text
Mine Kart. Crash & Craft 3D on nopea 3D-arcade kartingpeli, jossa rakennat oman autosi lohkoista, murskaat kilpailijat ja ajat radoilla, jotka romahtavat ympärilläsi.

RAKENNA KARTTISI
Kokoa 9×7×13 voxel-kartti puusta, kivestä, obsidiaanista, jäästä, TNT:stä ja slimestä. Valitse valmis esiasetus tai suunnittele jokainen lohko itse. Panssari painaa: jos menetät lohkoja törmäyksessä, karttisi kevenee, nopeutuu ja ketteröityy.

TÖRMÄÄ JA TAISTELE
Törmää vastustajiin, driftaa mutkissa ja käytä vempaimia: välittömät seinät, laavasanat, torpedot, meteorit ja porat. Riko seiniä, romahduta siltoja ja avaa oikoreittejä neljässä biomissa.

KOLME PELIMUOTOA
• Crash Cup — 8 karttia, 3 kierrosta puhdasta arcadea
• Voxel Derby — 6 kartin taistelu romahtavalla areenalla
• Boss Duel — 1 vastaan 1 Obsidian Bulldozeria vastaan

Kilpaile Tropical Atollilla, Canyon Minella, Ice Peaksilla ja Lava Calderalla. Nappaa boostit, ketjuta drift-turbo, tee ramppitemppuja ja nouse palkintokorokkeelle.

Yksinkertainen kosketusohjaus ja lyhyet lähdöt tekevät Mine Kartista täydellisen nopeaan peliin. Lataa ja lähde radalle!
```

**Mid:** karting peli; 3D ajopeli; lohkokarting; autonrakennuspeli; kilpailu taistelulla; voxel kilpailu
**Low:** rakenna kartti lohkoista; kilpailu tuhoamisella; ajopeli aseilla; pomovastus 1v1; arcade ajopeli; drift kilpailu 3D; auto lohkoista; kartin rakentaja
**Notes:** `karting` и `ajopeli` — основные; `lohko` — блок.

---

### 30 · Greek · `el-GR` · Wave 3

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Χτίσε καρτ από μπλοκ, διέλυσε αντιπάλους και κέρδισε αγώνες voxel 3D!
**Full:**

```text
Το Mine Kart. Crash & Craft 3D είναι ένα γρήγορο 3D arcade παιχνίδι αγώνων καρτ, όπου χτίζεις το δικό σου όχημα από μπλοκ, διαλύεις αντιπάλους και τρέχεις σε πίστες που καταρρέουν γύρω σου.

ΧΤΙΣΕ ΤΟ ΚΑΡΤ ΣΟΥ
Συναρμολόγησε ένα voxel καρτ 9×7×13 από ξύλο, πέτρα, οψιδιανό, πάγο, TNT και slime. Διάλεξε έτοιμο preset ή σχεδίασε κάθε μπλοκ μόνος σου. Η πανοπλία προσθέτει βάρος: αν χάσεις μπλοκ σε σύγκρουση, το καρτ γίνεται ελαφρύτερο, ταχύτερο και πιο ευέλικτο.

ΣΥΓΚΡΟΥΣΗ & ΜΑΧΗ
Χτύπα αντιπάλους, κάνε drift στις στροφές και χρησιμοποίησε gadget: άμεσους τοίχους, κουβάδες λάβας, τορπίλες, μετεωρίτες και τρυπάνια. Σπάσε τοίχους, γκρέμισε γέφυρες και άνοιξε συντομεύσεις σε τέσσερις βιοτόπους.

ΤΡΕΙΣ ΛΕΙΤΟΥΡΓΙΕΣ ΑΓΩΝΑ
• Crash Cup — 8 καρτ, 3 γύροι καθαρού arcade
• Voxel Derby — μάχη 6 καρτ σε αρένα που καταρρέει
• Boss Duel — 1 εναντίον 1 με τον Obsidian Bulldozer

Αγωνίσου στο Tropical Atoll, στο Canyon Mine, στο Ice Peaks και στο Lava Caldera. Πιάσε boost, σύνδεσε drift turbo, κάνε trick στις ράμπες και ανέβα στο βάθρο.

Απλά χειριστήρια αφής και σύντομοι αγώνες κάνουν το Mine Kart ιδανικό για γρήγορο παιχνίδι. Κατέβασέ το και ξεκίνα!
```

**Mid:** παιχνίδι αγώνων καρτ; παιχνίδι αγώνων 3D; καρτ από μπλοκ; παιχνίδι κατασκευής αυτοκινήτου; αγώνες με μάχη; voxel αγώνες
**Low:** χτίσε καρτ από μπλοκ; αγώνες με καταστροφή; παιχνίδι αγώνων με όπλα; αγώνας με αφεντικό; arcade αγώνες; drift αγώνες 3D; αυτοκίνητο από μπλοκ; κατασκευαστής καρτ
**Notes:** `καρτ` — kart; `αγώνες` — гонки. Латиница `voxel` и `3D` в греческом поиске — норма.

---

### 31 · Bulgarian · `bg-BG` · Wave 3

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Сглоби карт от блокчета, смачкай съперниците и победи в 3D voxel състезания!
**Full:**

```text
Mine Kart. Crash & Craft 3D е бърза 3D аркадна игра с картинг, в която сглобяваш собствената си машина от блокчета, смачкваш съперници и се състезаваш на писти, които се рушат около теб.

СГЛОБИ СВОЯ КАРТ
Събери 9×7×13 воксел карт от дърво, камък, обсидиан, лед, TNT и слуз. Избери готов пресет или проектирай всяко блокче сам. Бронята тежи: загубиш ли блокчета при сблъсък, картът става по-лек, по-бърз и по-пъргав.

БЛЪСКАЙ СЕ И СЕ БИЙ
Тарань съперниците, дрифти в завоите и използвай джаджи: мигновени стени, кофи с лава, торпеда, метеори и бормашини. Троши стени, срутвай мостове и откривай преки пътища в четири биома.

ТРИ РЕЖИМА
• Crash Cup — 8 картове, 3 обиколки чиста аркада
• Voxel Derby — битка с 6 картове на срутваща се арена
• Boss Duel — 1 срещу 1 срещу Obsidian Bulldozer

Състезавай се в Tropical Atoll, Canyon Mine, Ice Peaks и Lava Caldera. Хващай буустове, реди drift turbo, прави трикове на рампите и се качи на подиума.

Лесни сензорни контроли и кратки състезания правят Mine Kart идеална за бърза игра. Изтегли и стартирай!
```

**Mid:** игра карт състезания; 3D състезателна игра; карт от блокчета; игра строене на кола; състезания с битка; воксел състезания
**Low:** построй карт от блокчета; състезания с разрушение; състезателна игра с оръжия; състезание с бос; аркадна състезателна игра; дрифт състезания 3D; кола от блокчета; конструктор на картове
**Notes:** `карт` (kart) → мн. ч. `картове`; `карта` — карточка/карта, не использовать. `състезания` — гонки.

---

### 32 · Serbian · `sr-RS` · Wave 3

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Napravi kart od blokova, razbij rivale i pobedi u 3D voxel trkama!
**Full:**

```text
Mine Kart. Crash & Craft 3D su brze 3D arkadne trke kartingom u kojima gradiš sopstveni kart od blokova, razbijaš rivale i voziš stazama koje se ruše oko tebe.

NAPRAVI SVOJ KART
Sastavi 9×7×13 voxel kart od drveta, kamena, obsidijana, leda, TNT-a i slajma. Izaberi gotov preset ili dizajniraj svaki blok sam. Oklop dodaje težinu: izgubiš li blokove u sudaru, kart postaje lakši, brži i okretniji.

SUDARAJ SE I BORI
Udaraj rivale, driftuj kroz krivine i koristi gedžete: trenutne zidove, kante lave, torpeda, meteore i bušilice. Razbij zidove, sruši mostove i otvori prečice u četiri bioma.

TRI MODA
• Crash Cup — 8 kartova, 3 kruga čiste arkade
• Voxel Derby — bitka 6 kartova u areni koja se ruši
• Boss Duel — 1 na 1 protiv Obsidian Bulldozer

Vozi kroz Tropical Atoll, Canyon Mine, Ice Peaks i Lava Caldera. Uzmi boostove, naniži drift turbo, izvodi trikove na rampama i popni se na pobedničko postolje.

Jednostavne touch kontrole i kratke trke čine Mine Kart idealnim za brzu partiju. Preuzmi i startuj!
```

**Mid:** kart trke igra; 3D trke igra; kart od blokova; igra pravljenja auta; trke sa borbom; voxel trke
**Low:** napravi kart od blokova; trke sa razaranjem; trke sa oružjem; trka protiv bosa; arkadne trke; drift trke 3D; auto od blokova; graditelj kartova
**Notes:** Латиница — для Сербии/Боснии/Черногории. `trke` — гонки; `kart` — карт.

---

### 33 · Croatian · `hr-HR` · Wave 3

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Izgradi kart od blokova, razbij rivale i pobijedi u 3D voxel utrkama!
**Full:**

```text
Mine Kart. Crash & Craft 3D brze su 3D arkadne utrke kartingom u kojima gradite vlastiti kart od blokova, razbijate rivale i vozite stazama koje se ruše oko vas.

IZGRADI SVOJ KART
Sastavite 9×7×13 voxel kart od drva, kamena, obsidijana, leda, TNT-a i slimea. Odaberite gotov preset ili sami dizajnirajte svaki blok. Oklop dodaje težinu: izgubite li blokove u sudaru, kart postaje lakši, brži i okretniji.

SUDARAJTE SE I BORITE
Udarajte rivale, driftajte kroz zavoje i koristite gadgete: trenutne zidove, kante lave, torpeda, meteore i bušilice. Razbijte zidove, srušite mostove i otvorite prečice u četiri bioma.

TRI NAČINA
• Crash Cup — 8 kartova, 3 kruga čiste arkade
• Voxel Derby — bitka 6 kartova u areni koja se ruši
• Boss Duel — 1 na 1 protiv Obsidian Bulldozer

Vozite kroz Tropical Atoll, Canyon Mine, Ice Peaks i Lava Caldera. Uhvatite boostove, nanižite drift turbo, izvodite trikove na rampama i popnite se na pobjedničko postolje.

Jednostavne touch kontrole i kratke utrke čine Mine Kart idealnim za brzu partiju. Preuzmite i startajte!
```

**Mid:** kart utrke igra; 3D utrke igra; kart od blokova; igra gradnje auta; utrke s borbom; voxel utrke
**Low:** izgradi kart od blokova; utrke s uništenjem; utrke s oružjem; utrka protiv bossa; arkadne utrke; drift utrke 3D; auto od blokova; graditelj kartova
**Notes:** `utrke` — гонки; `kart` — карт. Хорватские формы, не сербские.

---

### 34 · Slovak · `sk-SK` · Wave 3

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Postav motokáru z blokov, nič súperov a vyhraj 3D voxelové preteky!
**Full:**

```text
Mine Kart. Crash & Craft 3D sú rýchle 3D arkádové preteky na motokárach, v ktorých si staviaš vlastnú motokáru z blokov, ničíš súperov a pretekáš sa na tratiach, ktoré sa rúcajú okolo teba.

POSTAV SI MOTOKÁRU
Zostav 9×7×13 voxelovú motokáru z dreva, kameňa, obsidiánu, ľadu, TNT a slizu. Vyber si hotový preset alebo navrhni každý blok sám. Pancier váži: ak v náraze stratíš bloky, motokára bude ľahšia, rýchlejšia a obratnejšia.

NARÁŽAJ A BOJUJ
Taranuj súperov, driftuj v zákrutách a používaj gadgety: okamžité steny, vedrá lávy, torpéda, meteority a vŕtačky. Nič steny, búraj mosty a objavuj skratky v štyroch biomoch.

TRI REŽIMY
• Crash Cup — 8 motokár, 3 kolá čistej arkádovky
• Voxel Derby — bitka 6 motokár v aréne, ktorá sa rúca
• Boss Duel — 1 na 1 proti Obsidian Bulldozer

Pretekaj sa v Tropical Atoll, Canyon Mine, Ice Peaks a Lava Caldera. Chytaj boosty, reťaz drift turbo, predvádzaj triky na rampách a vylez na pódium.

Jednoduché dotykové ovládanie a krátke preteky robia z Mine Kart ideálnu hru na rýchlu jazdu. Stiahni a štartuj!
```

**Mid:** kartová pretekárska hra; 3D pretekárska hra; motokára z blokov; hra stavanie auta; preteky s bitkou; voxel preteky
**Low:** postav motokáru z blokov; preteky s ničením; pretekárska hra so zbraňami; preteky s bossom; arkádová pretekárska hra; drift preteky 3D; auto z blokov; staviteľ motokár
**Notes:** `motokára` — точный термин; `karta` — карточка, не использовать.

---

### 35 · Bengali · `bn-IN` · Wave 3

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** ব্লক দিয়ে কার্ট বানান, প্রতিদ্বন্দ্বীদের ভাঙুন এবং 3D ভক্সেল রেস জিতুন!
**Full:**

```text
Mine Kart. Crash & Craft 3D একটি দ্রুতগতির 3D কার্ট রেসিং গেম, যেখানে আপনি ব্লক দিয়ে নিজের কার্ট বানান, প্রতিদ্বন্দ্বীদের ভাঙেন এবং চারপাশে ভেঙে পড়া ট্র্যাকে দৌড়ান।

নিজের কার্ট বানান
কাঠ, পাথর, অবসিডিয়ান, বরফ, TNT ও স্লাইম দিয়ে 9×7×13 ভক্সেল কার্ট তৈরি করুন। রেডি প্রিসেট বেছে নিন বা প্রতিটি ব্লক নিজে ডিজাইন করুন। আর্মার ওজন বাড়ায়: ধাক্কায় ব্লক হারালে কার্ট হালকা, দ্রুত ও চটপটে হয়ে যায়।

ধাক্কা ও লড়াই
প্রতিদ্বন্দ্বীদের ধাক্কা দিন, বাঁকে ড্রিফট করুন এবং গ্যাজেট ব্যবহার করুন: তাৎক্ষণিক দেয়াল, লাভার বালতি, টর্পেডো, উল্কা ও ড্রিল। দেয়াল ভাঙুন, সেতু ফেলে দিন এবং চারটি বায়োমে শর্টকাট খুলুন।

তিনটি রেস মোড
• Crash Cup — ৮টি কার্ট, ৩ ল্যাপের আর্কেড রেস
• Voxel Derby — ভেঙে পড়া অ্যারেনায় ৬টি কার্টের লড়াই
• Boss Duel — Obsidian Bulldozer-এর বিরুদ্ধে ১ বনাম ১

Tropical Atoll, Canyon Mine, Ice Peaks ও Lava Caldera-তে দৌড়ান। বুস্ট নিন, ড্রিফট টার্বো চেইন করুন, র্যাম্পে ট্রিক করুন এবং পোডিয়ামে উঠুন।

সহজ টাচ কন্ট্রোল আর ছোট রেস—দ্রুত খেলার জন্য Mine Kart পারফেক্ট। ডাউনলোড করুন এবং রেস শুরু করুন!
```

**Mid:** কার্ট রেসিং গেম; 3D রেসিং গেম; ব্লক কার্ট; গাড়ি বানানোর গেম; যুদ্ধ রেসিং; ভক্সেল রেসিং
**Low:** ব্লক দিয়ে কার্ট তৈরি; প্রতিদ্বন্দ্বী ধ্বংসের রেস; অস্ত্রসহ রেসিং গেম; বসের সাথে রেস; আর্কেড রেসিং গেম; 3D ড্রিফট রেস; ব্লক কার রেস; গাড়ি তৈরি গেম
**Notes:** Западная Бенгалия + Бангладеш. Англоязычные запросы закрывает `en-US`; `bn-IN` — для бенгальского. `kart`, `3D`, `Crash Cup` остаются как брендовые термины.

---

### 36 · Tamil · `ta-IN` · Wave 3

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** பிளாக்குகளால் கார்ட் உருவாக்கி, எதிரிகளை நொறுக்கி, 3D வோக்சல் ரேஸ் வெல்லுங்கள்!
**Full:**

```text
Mine Kart. Crash & Craft 3D வேகமான 3D கார்ட் ரேசிங் கேம். இதில் நீங்கள் பிளாக்குகளால் உங்கள் சொந்த கார்ட்டை உருவாக்கி, எதிரிகளை நொறுக்கி, சுற்றிலும் இடிந்துவிழும் டிராக்குகளில் பந்தயம் ஓட்டலாம்.

உங்கள் கார்ட்டை உருவாக்குங்கள்
மரம், கல், ஆப்சிடியன், பனி, TNT மற்றும் ஸ்லைம் கொண்டு 9×7×13 வோக்சல் கார்ட்டை இணைக்கவும். ரெடி பிரீசெட்டை தேர்வு செய்யுங்கள் அல்லது ஒவ்வொரு பிளாக்கையும் நீங்களே வடிவமைக்குங்கள். கவசம் எடையைக் கூட்டும்: மோதலில் பிளாக்குகள் போனால் கார்ட் இலகுவாகி, வேகமாகி, சுறுசுறுப்பாகும்.

மோதி போராடுங்கள்
எதிரிகளை மோதுங்கள், வளைவுகளில் டிரிஃப்ட் செய்யுங்கள், கேஜெட்டுகளைப் பயன்படுத்துங்கள்: உடனடி சுவர்கள், எரிமலை வாளிகள், டார்பிடோ, விண்கற்கள் மற்றும் துரப்பணங்கள். சுவர்களை உடையுங்கள், பாலங்களை வீழ்த்துங்கள், நான்கு பயோம்களில் குறுக்குவழிகளைத் திறங்கள்.

மூன்று ரேஸ் முறைகள்
• Crash Cup — 8 கார்ட்கள், 3 லேப் ஆர்கேட் ரேஸ்
• Voxel Derby — இடிந்துவிழும் அரங்கில் 6 கார்ட் போர்
• Boss Duel — Obsidian Bulldozer-க்கு எதிராக 1v1

Tropical Atoll, Canyon Mine, Ice Peaks, Lava Caldera-வில் பந்தயம் ஓட்டுங்கள். பூஸ்ட் எடுங்கள், டிரிஃப்ட் டர்போவை இணையுங்கள், ரேம்பில் ட்ரிக் செய்யுங்கள், போடியத்தில் ஏறுங்கள்.

எளிய டச் கண்ட்ரோல் மற்றும் குறுகிய ரேஸ்கள் — வேகமாக விளையாட Mine Kart சரியானது. பதிவிறக்கி ரேஸைத் தொடங்குங்கள்!
```

**Mid:** கார்ட் ரேசிங் கேம்; 3D ரேசிங் கேம்; பிளாக் கார்ட்; கார் உருவாக்கும் கேம்; போர் ரேசிங்; வோக்சல் ரேசிங்
**Low:** பிளாக்கில் கார்ட் உருவாக்கு; எதிரிகளை அழிக்கும் ரேஸ்; ஆயுதத்துடன் ரேசிங் கேம்; பாஸுடன் ரேஸ்; ஆர்கேட் ரேசிங் கேம்; 3D டிரிஃப்ட் ரேஸ்; பிளாக் கார் ரேஸ்; கார்ட் உருவாக்கும் கேம்
**Notes:** Тамилнад + Шри-Ланка. Англоязычные запросы закрывает `en-US`; `ta-IN` — для тамильского. `3D`, `kart` понятны и остаются в тексте.

---

### 37 · Telugu · `te-IN` · Wave 3

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** బ్లాకులతో కార్ట్ నిర్మించి, ప్రత్యర్థులను నాశనం చేసి, 3D వాక్సెల్ రేస్ గెలవండి!
**Full:**

```text
Mine Kart. Crash & Craft 3D ఒక వేగవంతమైన 3D కార్ట్ రేసింగ్ గేమ్. ఇందులో మీరు బ్లాకులతో మీ సొంత కార్ట్‌ను నిర్మించి, ప్రత్యర్థులను నాశనం చేసి, చుట్టూ కూలిపోయే ట్రాక్‌లపై రేస్ చేయవచ్చు.

మీ కార్ట్‌ను నిర్మించండి
చెక్క, రాయి, ఆబ్సిడియన్, మంచు, TNT మరియు స్లైమ్‌తో 9×7×13 వాక్సెల్ కార్ట్‌ను జోడించండి. రెడీ ప్రీసెట్ ఎంచుకోండి లేదా ప్రతి బ్లాక్‌ను మీరే డిజైన్ చేయండి. ఆర్మర్ బరువు పెంచుతుంది: ఢీకొన్నప్పుడు బ్లాకులు పోతే కార్ట్ తేలికగా, వేగంగా, చురుకుగా మారుతుంది.

ఢీకొని పోరాడండి
ప్రత్యర్థులను ఢీకొట్టండి, మలుపుల్లో డ్రిఫ్ట్ చేయండి, గాడ్జెట్‌లు వాడండి: తక్షణ గోడలు, లావా బకెట్లు, టార్పెడోలు, ఉల్కలు మరియు డ్రిల్లు. గోడలను పగలగొట్టండి, వంతెనలను కూల్చండి, నాలుగు బయోమ్‌లలో షార్ట్‌కట్‌లు తెరవండి.

మూడు రేస్ మోడ్‌లు
• Crash Cup — 8 కార్ట్‌లు, 3 ల్యాప్‌ల ఆర్కేడ్ రేస్
• Voxel Derby — కూలిపోయే అరేనాలో 6 కార్ట్‌ల పోరాటం
• Boss Duel — Obsidian Bulldozerతో 1v1

Tropical Atoll, Canyon Mine, Ice Peaks మరియు Lava Calderaలో రేస్ చేయండి. బూస్ట్‌లు తీసుకోండి, డ్రిఫ్ట్ టర్బోను కలపండి, ర్యాంప్‌లపై ట్రిక్‌లు చేయండి, పోడియం ఎక్కండి.

సులభమైన టచ్ కంట్రోల్స్ మరియు చిన్న రేస్‌లు — త్వరగా ఆడేందుకు Mine Kart సరైనది. డౌన్‌లోడ్ చేసి రేస్ ప్రారంభించండి!
```

**Mid:** కార్ట్ రేసింగ్ గేమ్; 3D రేసింగ్ గేమ్; బ్లాక్ కార్ట్; కార్ తయారీ గేమ్; యుద్ధ రేసింగ్; వాక్సెల్ రేసింగ్
**Low:** బ్లాకులతో కార్ట్ తయారు; ప్రత్యర్థులను నాశనం చేసే రేస్; ఆయుధాలతో రేసింగ్ గేమ్; బాస్‌తో రేస్; ఆర్కేడ్ రేసింగ్ గేమ్; 3D డ్రిఫ్ట్ రేస్; బ్లాక్ కార్ రేస్; కార్ట్ తయారీ గేమ్
**Notes:** Андхра-Прадеш + Телангана. Англоязычные запросы закрывает `en-US`; `te-IN` — для телугу. `3D`, `kart` понятны и остаются в тексте.

---

### 38 · Marathi · `mr-IN` · Wave 3

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** ब्लॉकपासून कार्ट बनवा, प्रतिस्पर्ध्यांना तोडा आणि 3D व्हॉक्सेल शर्यत जिंका!
**Full:**

```text
Mine Kart. Crash & Craft 3D हा वेगवान 3D कार्ट रेसिंग गेम आहे, ज्यात तुम्ही ब्लॉकपासून स्वतःची कार्ट बनवता, प्रतिस्पर्ध्यांना तोडता आणि भोवती कोसळणाऱ्या ट्रॅकवर शर्यत करता.

तुमची कार्ट बनवा
लाकूड, दगड, ऑब्सिडियन, बर्फ, TNT आणि स्लाइमने 9×7×13 व्हॉक्सेल कार्ट जोडा. तयार प्रीसेट निवडा किंवा प्रत्येक ब्लॉक स्वतः डिझाइन करा. चिलखत वजन वाढवते: टक्करेत ब्लॉक गेले तर कार्ट हलकी, वेगवान आणि चपळ होते.

टक्कर आणि युद्ध
प्रतिस्पर्ध्यांना टक्कर द्या, वळणावर ड्रिफ्ट करा आणि गॅजेट वापरा: तात्काळ भिंती, लाव्हा बादली, टॉर्पेडो, उल्का आणि ड्रिल. भिंती तोडा, पूल कोसळा आणि चार बायोममध्ये शॉर्टकट उघडा.

तीन रेस मोड
• Crash Cup — 8 कार्ट, 3 लॅप आर्केड शर्यत
• Voxel Derby — कोसळणाऱ्या अरेनामध्ये 6 कार्टची लढाई
• Boss Duel — Obsidian Bulldozer विरुद्ध 1v1

Tropical Atoll, Canyon Mine, Ice Peaks आणि Lava Caldera वर शर्यत करा. बूस्ट घ्या, ड्रिफ्ट टर्बो जोडा, रॅम्पवर ट्रिक करा आणि पोडियमवर चढा.

सोपे टच कंट्रोल आणि छोट्या शर्यती — पटकन खेळण्यासाठी Mine Kart परफेक्ट आहे. डाउनलोड करा आणि शर्यत सुरू करा!
```

**Mid:** कार्ट रेसिंग गेम; 3D रेसिंग गेम; ब्लॉक कार्ट; गाडी बनवण्याचा गेम; युद्ध रेसिंग; व्हॉक्सेल रेसिंग
**Low:** ब्लॉकपासून कार्ट बनवा; प्रतिस्पर्ध्यांचा नाश करणारी शर्यत; शस्त्रांसह रेसिंग गेम; बॉसशी शर्यत; आर्केड रेसिंग गेम; 3D ड्रिफ्ट शर्यत; ब्लॉक कार शर्यत; कार्ट बनवण्याचा गेम
**Notes:** Махараштра. Англоязычные запросы закрывает `en-US`; `mr-IN` — для маратхи. `3D`, `kart` понятны и остаются в тексте.

---

### 39 · Hebrew · `he-IL` · Wave 3

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** בנה קארטינג מבלוקים, רסק יריבים וזכה במירוצי ווקסל תלת-ממד!
**Full:**

```text
Mine Kart. Crash & Craft 3D הוא משחק מרוצי קארטינג תלת-ממד מהיר, שבו אתם בונים את הקארט שלכם מבלוקים, מרסקים יריבים ומתחרים במסלולים שמתפרקים סביבכם.

בנו את הקארט שלכם
הרכיבו קארט ווקסל בגודל 9×7×13 מעץ, אבן, אובסידיאן, קרח, TNT וסליים. בחרו פריסט מוכן או עצבו כל בלוק בעצמכם. השריון מוסיף משקל: אם מאבדים בלוקים בהתנגשות, הקארט נעשה קל, מהיר וזריז יותר.

התנגשו והילחמו
התנגשו ביריבים, עשו דריפט בפניות והפעילו גאדג'טים: קירות מיידיים, דליי לבה, טורפדו, מטאורים ומקדחות. שברו קירות, הפילו גשרים ופתחו קיצורי דרך בארבע ביומות.

שלושה מצבי מרוץ
• Crash Cup — 8 קארטים, 3 הקפות של מרוץ ארקייד
• Voxel Derby — קרב 6 קארטים בזירה שמתמוטטת
• Boss Duel — 1 נגד 1 מול Obsidian Bulldozer

התחרו ב-Tropical Atoll, Canyon Mine, Ice Peaks ו-Lava Caldera. תפסו בוסטים, שרשרו דריפט טורבו, עשו טריקים ברמפות ועלו לפודיום.

שליטה פשוטה במגע ומרוצים קצרים הופכים את Mine Kart למושלם למשחק מהיר. הורידו והתחילו לרוץ!
```

**Mid:** משחק מרוצי קארט; משחק מרוצים 3D; קארט מבלוקים; משחק בניית מכונית; מרוצים עם קרב; מרוצי ווקסל
**Low:** בנה קארט מבלוקים; מרוצים עם הרס; משחק מרוצים עם נשקים; מרוץ נגד בוס; משחק מרוצים ארקייד; מרוץ דריפט 3D; מכונית מבלוקים; בונה קארטים
**Notes:** Иврит RTL. Латиница `3D` и названия трасс — норма. `קארטינג` — karting.

---

### 40 · Swahili · `sw-KE` · Wave 3

**Title:** `Mine Kart. Crash & Craft 3D`
**Short:** Jenga kart kutoka vitalu, vunja wapinzani na ushinde mbio za voxel 3D!
**Full:**

```text
Mine Kart. Crash & Craft 3D ni mchezo wa mbio za kart wa 3D wenye kasi, ambapo unajenga kart yako mwenyewe kwa vitalu, unavunja wapinzani na unakimbia kwenye njia za mbio zinazoanguka kuzunguka.

JENGA KART YAKO
Unganisha kart ya voxel ya 9×7×13 kwa mbao, jiwe, obsidian, barafu, TNT na slime. Chagua preset tayari au buni kila kitu kwa mkono. Silaha huongeza uzito: ukipoteza vitalu kwenye mgongano, kart yako inakuwa nyepesi, haraka zaidi na nyumbufu.

GONGA NA PIGANA
Gonga wapinzani, fanya drift kwenye kona na tumia vifaa: kuta za papo hapo, ndoo za lava, torpedo, meteoriti na drill. Vunja kuta, angusha madaraja na ufungue njia za mkato katika mazingira manne.

MODI TATU ZA MBIO
• Crash Cup — kart 8, mizunguko 3 ya mbio za arcade
• Voxel Derby — pigano la kart 6 kwenye uwanja unaoanguka
• Boss Duel — 1 dhidi ya 1 na Obsidian Bulldozer

Kimbia Tropical Atoll, Canyon Mine, Ice Peaks na Lava Caldera. Chukua boost, unganisha drift turbo, fanya triki kwenye ramp na upande podium.

Vidhibiti rahisi vya kugusa na mbio fupi hufanya Mine Kart kuwa bora kwa mchezo wa haraka. Pakua na uanze mbio!
```

**Mid:** mchezo wa mbio za kart; mchezo wa mbio 3D; kart ya vitalu; mchezo wa kutengeneza gari; mbio za vita; mbio za voxel
**Low:** jenga kart kwa vitalu; mbio za kuharibu wapinzani; mchezo wa mbio na silaha; mbio dhidi ya bosi; mchezo wa mbio arcade; mbio za drift 3D; gari la vitalu; mjenzi wa kart
**Notes:** Кения, Танзания, Уганда. `mbio` — гонки; `kart` — карт; английские `3D`, `arcade` понятны.


---

## 11. Проверка лимитов

Все 40 локалей проверены: название — 27/30, краткое описание — максимум 79/80, полное — максимум 1 228/4 000.
Полное описание намеренно 900–1 200 символов для большинства локалей; CJK-локали короче, потому что иероглифы плотнее. Лимит 4 000 — не цель.

| # | Locale | Язык | Title | Short | Full |
|---|--------|------|-------|-------|------|
| 01 | `en-US` | English (US) | 27 | 54 | 1087 |
| 02 | `ru-RU` | Russian | 27 | 65 | 1056 |
| 03 | `pt-BR` | Portuguese (Brazil) | 27 | 67 | 1073 |
| 04 | `es-419` | Spanish (Latin America) | 27 | 75 | 1111 |
| 05 | `id-ID` | Indonesian | 27 | 68 | 1025 |
| 06 | `hi-IN` | Hindi | 27 | 72 | 1026 |
| 07 | `tr-TR` | Turkish | 27 | 72 | 1025 |
| 08 | `ja-JP` | Japanese | 27 | 35 | 555 |
| 09 | `ko-KR` | Korean | 27 | 39 | 606 |
| 10 | `de-DE` | German | 27 | 67 | 1142 |
| 11 | `fr-FR` | French | 27 | 63 | 1207 |
| 12 | `vi-VN` | Vietnamese | 27 | 69 | 1009 |
| 13 | `th-TH` | Thai | 27 | 59 | 862 |
| 14 | `it-IT` | Italian | 27 | 71 | 1066 |
| 15 | `pl-PL` | Polish | 27 | 64 | 1062 |
| 16 | `ar` | Arabic | 27 | 60 | 924 |
| 17 | `fil-PH` | Filipino | 27 | 69 | 1132 |
| 18 | `ms-MY` | Malay | 27 | 68 | 1102 |
| 19 | `zh-CN` | Chinese (Simplified) | 27 | 23 | 425 |
| 20 | `zh-TW` | Chinese (Traditional) | 27 | 23 | 426 |
| 21 | `uk-UA` | Ukrainian | 27 | 64 | 1010 |
| 22 | `nl-NL` | Dutch | 27 | 57 | 1049 |
| 23 | `ro-RO` | Romanian | 27 | 77 | 1114 |
| 24 | `cs-CZ` | Czech | 27 | 65 | 1029 |
| 25 | `hu-HU` | Hungarian | 27 | 74 | 1150 |
| 26 | `sv-SE` | Swedish | 27 | 62 | 998 |
| 27 | `da-DK` | Danish | 27 | 51 | 994 |
| 28 | `nb-NO` | Norwegian | 27 | 51 | 1002 |
| 29 | `fi-FI` | Finnish | 27 | 69 | 1108 |
| 30 | `el-GR` | Greek | 27 | 69 | 1145 |
| 31 | `bg-BG` | Bulgarian | 27 | 76 | 1048 |
| 32 | `sr-RS` | Serbian | 27 | 66 | 1011 |
| 33 | `hr-HR` | Croatian | 27 | 69 | 1054 |
| 34 | `sk-SK` | Slovak | 27 | 67 | 1049 |
| 35 | `bn-IN` | Bengali | 27 | 72 | 1015 |
| 36 | `ta-IN` | Tamil | 27 | 79 | 1228 |
| 37 | `te-IN` | Telugu | 27 | 79 | 1131 |
| 38 | `mr-IN` | Marathi | 27 | 75 | 991 |
| 39 | `he-IL` | Hebrew | 27 | 59 | 900 |
| 40 | `sw-KE` | Swahili | 27 | 70 | 1101 |
