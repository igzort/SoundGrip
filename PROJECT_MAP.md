# SOUNDGRIP — Архитектура и команды

## Основные файлы проекта (`C:\python projects\SoundGrip\`)
- `main.py` — ядро геймплея (`GameWidget`), цикл `update(dt)`, мультитач-трекинг и плазменный резак, спавн и разрезание сфер.
- `app.py` — класс приложения (`RhythmSlasherApp`), переключение экранов, фоновая музыка меню и слайдеры настроек.
- `constants.py` — игровые константы физики, фаз, таймингов, палитр и адаптивный масштаб `_sc()`.
- `entities.py` — сущность летящей фигуры (`FlySphere`), математика траекторий, геометрия и выбор фигур (`pick_figure`, `figure_rgb`).
- `game_ui.py` — внутриигровые виджеты: `PauseMenu`, `PauseMenuItem`, индикатор комбо `PerfectBar`, объёмный текст `BevelLabel`.
- `game_hud.py` — миксин HUD и финиша (`GameHudMixin`): полоска прогресса трека, шестерёнка паузы, финальный экран счёта с кнопками «Повторить» / «В главное меню».
- `game_audio_pause.py` — миксин аудио и паузы (`GameAudioPauseMixin`): загрузка/перемотка треков, пауза/возобновление, настройки громкости и вибрации.
- `effects_showcase.py` — миксин витрины эффектов (`EffectsShowcaseMixin`).
- `android_audio.py` — нативный `_AndroidMediaPlayerSound` через `jnius` (`android.media.MediaPlayer`) для точной паузы/продолжения без сброса в `0.0`.
- `menu.py` — главное меню (`MenuWidget`), выбор треков, неоновые кнопки (`MenuItem`), звук клика (`_click_play`).
- `effects.py` — частицы, шейдеры сфер и финишная Чёрная Дыра (`FinishBlackHoleEffect`, строки ~2105–2260), фоновый гиперпрыжок (`HyperspaceBgEffect`).
- `tracks.py` — реестр треков, пути к MP3 в корне и загрузка карт из `beatmaps/`.
- `beatmap_gen.py` / `beat_detector.py` — скрипты анализа MP3 и генерации JSON-карт в `beatmaps/`.
- `beatmaps/` — папка с предгенерированными JSON-картами нот.
- Треки в корне: `blue-marine.mp3`, `Chaoz Fantasy.mp3`, `paragonx9-deflection_mini.mp3`, `Red_13.mp3`, `Sparkler.mp3`.

## Частые операции
- **Обновить карту для MP3 вручную:** заменить `.mp3` в корне -> удалить старый `.json` в `beatmaps\` -> запустить `python beatmap_gen.py` (если имя новое — прописать в `tracks.py`).
- **Тест финиша на ПК:** клавиша `F` во время игры (перематывает трек на `track_duration - 5.0` с).
- **Сборка APK (WSL):**
  `cp "/mnt/c/python projects/SoundGrip/"{main.py,app.py,constants.py,entities.py,game_ui.py,game_hud.py,game_audio_pause.py,effects_showcase.py,android_audio.py,effects.py,menu.py,tracks.py,beatmap_gen.py,beat_detector.py} ~/soundgrip_build/ && cd ~/soundgrip_build && export PATH="/home/igzort/soundgrip_build/venv/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" && buildozer android debug`
- **Установка на realme 8 Pro:**
  `adb install -r -d ~/soundgrip_build/bin/soundgrip-0.1-armeabi-v7a_arm64-v8a-debug.apk`
