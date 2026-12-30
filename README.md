# Лапы на руль (Turbo Paws)

Воксельные гонки на картах, которые игрок собирает из блоков. Дрифт с тремя ступенями искр, предметы, трюки на трамплинах, прокачка. Сделано на Defold 1.14, выходит в вебе: Яндекс Игры и другие площадки через Playgama Bridge, отдельная сборка для Poki. На русском игра называется «Лапы на руль», на остальных языках Turbo Paws.

## Что внутри

- Мастерская: карт строится на сетке 9×7×13 из 23 видов блоков, до 110 штук. Мотор прибавляет скорость, поршень разгон, резина управление, камень и железо защищают. Слизь, магнит, облако, динамит, пружина, винт, шипы и пушка работают в гонке.
- От ударов блоки отлетают, на новом круге карт снова целый. Новые блоки лежат на трассе, продаются в мастерской и даются за места.
- 10 трасс из кубиков по 3 круга, у каждой есть зеркальный вариант: пляж, джунгли, сладкая долина, снежный пик, шахта с лавой, ночной город, пустыня с пирамидой, осенняя ферма, замок с привидениями, острова в облаках.
- 7 кубков в трёх классах скорости, быстрая гонка, заезд на время с призраком и медалями.
- Гонка на вылет: первый карт выбывает через 24 секунды, потом по одному каждые 13. Побеждает последний оставшийся.
- Игра вдвоём на одном экране компьютера: клавиатура на двоих или геймпады, обычная гонка или на вылет.
- 12 гонщиков со своими приёмами, 8 готовых картов, каждый можно перестроить, 12 красок, 7 следов за колёсами. Мотор, разгон, шины и турбо качаются до 5 уровня.
- Задания, подарок за заход, магазин, таблица рекордов, 6 языков, клавиатура, геймпад и касания.

## Сборка

```bash
python tools/kart/build.py bridge --zip     # turbo_paws_yandex.zip
python tools/kart/build.py poki --zip       # turbo_paws_poki.zip
python tools/kart/build.py bridge --debug   # отладочная, dist/web/bridge_debug
```

Нужны Python 3, Node.js, ffmpeg, установленный Defold и интернет (библиотеки площадок). Другие ключи описаны в начале [build.py](tools/kart/build.py).

## Как игра загружается

До первой гонки скачивается меньше 6 МБ, вся сборка весит около 24 МБ: каждая трасса добавляет примерно 2 МБ.

- В основной архив входит только пляж. Остальные трассы лежат рядом с `index.html`, в `packs/<трасса>.z`: игра докачивает их, пока идёт гонка (`src/view/packs.lua`).
- Файлы `*.z` пакует [squeeze.js](tools/kart/squeeze.js): точки моделей превращаются в разности, цвета в байты, потом gzip. Геометрия становится вдвое меньше и восстанавливается байт в байт.
- Картинки меню едут отдельно, в WebP (`atlas/`). В архиве движка вместо них крошечные заготовки.
- Страница качает всё сразу и сама распаковывает: [kart_load.js](webres/web/kart_load.js). Если площадка медлит, загрузка её не ждёт.
- [cull.js](tools/kart/cull.js) объезжает трассу камерой, выбрасывает грани, которых не видно ниоткуда, и запоминает, какие куски видны с каждого участка дороги. Запускать после `track.sh`. Целые модели остаются в `dist/tracks_full`.

## Где что лежит

| Папка | Что в ней |
|---|---|
| `src/sim` | правила гонки без движка: физика, соперники, предметы. Проверяются в LuaJIT |
| `src/game`, `src/view` | сцена, камера, эффекты, загрузка трасс |
| `src/ui` | меню, экран гонки, окна |
| `src/data` | баланс, товары, языки. `src/data/gen` создаётся скриптами, руками не править |
| `src/meta`, `src/platform` | сохранение, награды, реклама, покупки, звук |
| `app` | коллекции и скрипты Defold |
| `art` | модели, текстуры, свет, звук, картинки интерфейса |
| `webres/web` | шаблоны страницы и настройки Playgama Bridge |
| `tools/kart` | сборка, генераторы и проверки |
| `store` | тексты, обложки и снимки для витрины |

Модели, трассы, свет и иконки делает Blender 5.2 без окна по скриптам из `tools/kart/blender`. Готовые файлы уже в репозитории, Blender нужен, только если что-то менять:

```bash
blender -b --factory-startup --python tools/kart/blender/build_karts.py     # гонщики и колёса
blender -b --factory-startup --python tools/kart/blender/build_items.py     # предметы
blender -b --factory-startup --python tools/kart/blender/build_movers.py    # то, что движется на трассах
blender -b --factory-startup --python tools/kart/blender/build_icons.py     # значки гаража и мастерской
blender -b --factory-startup --python tools/kart/blender/build_logo.py      # название из кубиков
<python из Blender> tools/kart/pixels.py                                    # пиксельные текстуры земли и блоков
<python из Blender> tools/kart/synth_audio.py                               # звуки, которых нет среди записей: привидение, овца, пушка
bash tools/kart/track.sh beach                                              # трасса и её свет, 2–4 минуты
node tools/kart/cull.js beach                                               # убрать невидимые грани, 1–2 минуты
python tools/kart/tracks.py && python tools/kart/objects.py                 # файлы Defold для них
```

### Новая трасса

1. Дорога, земля и свет: `tools/kart/blender/tracks/<трасса>.py`. Общие детали вроде бортов, фонарей и трамплинов берутся из `trackkit.py`, свои дома и деревья лежат в `props_<трасса>.py`.
2. Имя дописать в `ORDER` в `tools/kart/tracks.py`, цвета неба и тумана в `src/data/themes_db.lua`, трассу, кубок и медали в `src/data/cups_db.lua`, блоки в `src/data/blocks_db.lua`.
3. Название `t_<трасса>` на шести языках в `src/data/lang`, картинка 360×225 в `art/thumbs`, музыка в `tools/kart/build_audio.py`.
4. Запустить `track.sh`, `cull.js` и `tracks.py`, потом `test_race.lua <трасса>`. Время для медалей подскажет `medals.lua <трасса>`.

## Как устроены карты из блоков

| Файл | Что в нём |
|---|---|
| `src/data/blocks_db.lua` | виды блоков: вес, прочность, цена, что лежит на какой трассе. Буква `code` хранится в сохранениях, менять её нельзя |
| `src/data/frames_db.lua` | восемь рам и заводские сборки: слои из букв |
| `src/sim/build.lua` | что можно поставить, характеристики карта, что отлетает от удара |
| `src/view/block_mesh.lua` | модель карта: лишние грани выброшены, углы затенены. На карт один вызов отрисовки |
| `src/game/workshop.lua`, `src/game/stage.lua` | мастерская: выбор клетки, отмена, симметрия, запас блоков |

Картинки для витрины и гаража берут ту же модель, что и игра: `tools/kart/dump_karts.lua` выгружает её, `tools/kart/blender/blockkart.py` рисует.

## Экран на двоих

- Кто на какой клавише, решает `app/ui.gui_script`: у каждой клавиши своё действие, а смысл зависит от того, один игрок или двое. Один геймпад достаётся второму игроку, два делятся по номерам.
- `src/game/scene.lua` держит двух игроков в `s.race.humans` и две камеры, `app/game.render_script` рисует мир дважды, `src/ui/hud2.lua` показывает обе половины экрана.
- Монеты, блоки и задания идут за того, кто приехал выше.

## Проверки

```bash
luajit tools/kart/check_lua.lua        # синтаксис
luajit tools/kart/check_lang.lua       # ключи всех языков, буквы в шрифте, картинки значков
luajit tools/kart/test_build.lua       # блоки: сборка, характеристики, удары
luajit tools/kart/test_meta.lua        # монеты, кубки, покупки, запас блоков
luajit tools/kart/test_race.lua beach  # гонки восьми соперников без картинки
luajit tools/kart/test_modes.lua       # гонка на вылет, двое игроков, приёмы гонщиков, новые блоки
node tools/kart/play.js dist/web/bridge_debug dist/play   # сценарии в невидимом браузере, со снимками
node tools/kart/load_test.js dist/web/bridge --net=10000,60 # сколько игра грузится на медленной сети
```

## Выпуск

Порядок действий для Яндекс Игр: [docs/RELEASE_YANDEX.md](docs/RELEASE_YANDEX.md). Источники звука и музыки: [art/audio/CREDITS.md](art/audio/CREDITS.md). Шрифт Rubik, лицензия OFL: [OFL-Rubik.txt](tools/kart/ui_src/OFL-Rubik.txt).

## Картинки и ролик для витрин

```bash
blender -b --factory-startup --python tools/kart/blender/build_cover.py     # картинки для обложек
node tools/kart/gen_store.js covers                                         # обложки, иконка, картинка для Google Play
python tools/kart/build.py bridge --bench                                   # сборка с командами, нужна для съёмки
blender -b --factory-startup --python tools/kart/trailer/captions.py        # надписи ролика
node tools/kart/trailer/shoot.js                                            # съёмка ролика по кадрам
node tools/kart/trailer/shoot.js --ru build_ui                              # план с надписями для русского ролика
node tools/kart/trailer/edit.js                                             # монтаж и звук, 30 секунд
node tools/kart/gen_store.js screens dist/web/bridge_bench                  # снимки на шести языках, два кадра берутся из ролика
```

Для Google Play всё лежит в `store/google_play`. Музыка ролика: Neon Sign Circuit (climax), MintoDog, CC0.

## Прежний прототип

Сборка из блоков и воксельный мир пришли из прототипа Block Kart. Он лежал в этом репозитории с рекламой Unity и аналитикой для Android. Последний коммит с ним: `762da34`. От него остались папки `release_build` со сборками для Android и `store_assets` с картинками для Google Play.
