# Лапы на руль (Turbo Paws)

Аркадные 3D-гонки на картах со зверями: дрифт с тремя ступенями искр, предметы, трюки на трамплинах, прокачка. Сделано на Defold 1.14, выходит в вебе: Яндекс Игры и другие площадки через Playgama Bridge, отдельная сборка для Poki. На русском игра называется «Лапы на руль», на остальных языках Turbo Paws.

## Что внутри

- 6 трасс по 3 круга, у каждой есть зеркальный вариант: пляж, джунгли, сладкая долина, снежный пик, шахта с лавой, ночной город.
- 5 кубков в трёх классах скорости, быстрая гонка, заезд на время с призраком и медалями.
- 8 гонщиков со своими приёмами, 8 картов, 12 красок, 7 следов за колёсами. Мотор, разгон, шины и турбо качаются до 5 уровня.
- Задания, подарок за заход, магазин, таблица рекордов, 6 языков, клавиатура, геймпад и касания.

## Сборка

```bash
python tools/kart/build.py bridge --zip     # turbo_paws_yandex.zip
python tools/kart/build.py poki --zip       # turbo_paws_poki.zip
python tools/kart/build.py bridge --debug   # отладочная, dist/web/bridge_debug
```

Нужны Python 3, установленный Defold и интернет (библиотеки площадок). Другие ключи описаны в начале [build.py](tools/kart/build.py).

В основной архив входит только пляж. Остальные пять трасс лежат рядом с `index.html`, в `packs/<трасса>.zip`: игра докачивает их, пока идёт гонка, поэтому первый запуск весит вдвое меньше.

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
blender -b --factory-startup --python tools/kart/blender/build_karts.py     # карты и гонщики
bash tools/kart/track.sh beach                                              # трасса и её свет, 2–4 минуты
python tools/kart/tracks.py && python tools/kart/objects.py                 # файлы Defold для них
```

## Проверки

```bash
luajit tools/kart/check_lua.lua        # синтаксис
luajit tools/kart/check_lang.lua       # ключи всех языков
luajit tools/kart/test_meta.lua        # монеты, кубки, покупки
luajit tools/kart/test_race.lua beach  # гонки восьми соперников без картинки
node tools/kart/play.js dist/web/bridge_debug dist/play   # сценарии в невидимом браузере, со снимками
```

## Выпуск

Порядок действий для Яндекс Игр: [docs/RELEASE_YANDEX.md](docs/RELEASE_YANDEX.md). Источники звука и музыки: [art/audio/CREDITS.md](art/audio/CREDITS.md). Шрифт Rubik, лицензия OFL: [OFL-Rubik.txt](tools/kart/ui_src/OFL-Rubik.txt).

## Прежний прототип

До этой версии в репозитории был прототип Block Kart с рекламой Unity и аналитикой для Android. Последний коммит с ним: `762da34`. От него остались папки `release_build` со сборками для Android и `store_assets` с картинками для Google Play.
