# -*- coding: utf-8 -*-
"""SoundGrip ? ?????????? RhythmSlasherApp.

????? ??????? ?? main.py ? ????????? ?????? app.py.
?????? ???????? ? main.py: `from app import RhythmSlasherApp`.
"""

import os
import json
import time

from kivy.app import App
from kivy.clock import Clock

from kivy.core.window import Window
from kivy.uix.floatlayout import FloatLayout

import tracks as tracklib

from constants import *
from constants import _sc

from menu import MenuWidget

from progress_store import ProgressStore

class RhythmSlasherApp(App):
    """SoundGrip: СЃС‚Р°СЂС‚РѕРІРѕРµ РјРµРЅСЋ -> РёРіСЂР° -> РјРµРЅСЋ.

    РўСЂРµРє Рё РіСЂРѕРјРєРѕСЃС‚СЊ Р¶РёРІСѓС‚ РІ РїСЂРёР»РѕР¶РµРЅРёРё: РјРµРЅСЋ С‚РѕР»СЊРєРѕ РІС‹Р±РёСЂР°РµС‚ Рё Р·РѕРІС‘С‚
    РєРѕР»Р±СЌРєРё (on_play / on_volume / on_exit / on_effects), РёРіСЂР° -- GameWidget.
    """

    def build(self):
        from main import GameWidget, _map_from_argv  # локально, чтобы не зациклить импорт main <-> app
        self.title = 'SoundGrip'
        if Window is not None:
            Window.clearcolor = (0, 0, 0, 1)
        self.volume = self._load_volume(0.8)
        self.spawn_mode = 'auto'   # 'auto' | 'pc' | 'android'
        self._menu_music_playing = False
        self._menu_sound = None
        self._menu_music_lock_until = 0.0
        self.progress = ProgressStore(self.user_data_dir)
        self.tracks = tracklib.list_tracks()
        want = _map_from_argv()
        self.track = next((t for t in self.tracks if t.map_name == want), None)
        if self.track is None and self.tracks:
            self.track = self.tracks[0]
        print('[SoundGrip] С‚СЂРµРєРѕРІ РІ РјРµРЅСЋ: %d%s'
              % (len(self.tracks),
                 '' if tracklib.has_ffmpeg()
                 else ' (ffmpeg РЅРµ РЅР°Р№РґРµРЅ -- РЅРѕРІС‹Рµ РєР°СЂС‚С‹ РЅРµ СЃРѕР±СЂР°С‚СЊ)'))

        self.root_w = FloatLayout()
        self.game = GameWidget(track=self.track, volume=self.volume,
                               on_menu=self.show_menu,
                               progress=self.progress)
        self.menu = MenuWidget(on_play=self.start_game,
                               on_exit=self.stop,
                               on_volume=self.set_volume,
                               on_effects=self.start_effects,
                               on_exit_effects=self.exit_effects,
                               on_offset_change=self._on_offset_change,
                               on_scale_change=self._on_scale_change,
                               on_scale_mode=self._on_scale_mode,
                                on_difficulty=self.set_difficulty,
                               progress=self.progress)
        self.menu.set_game(self.game)          # С‡РµРєР±РѕРєСЃС‹/РґРµРјРѕ <Р­С„С„РµРєС‚С‹>
        self.menu.set_volume(self.volume)
        if self._menu_sound is not None:
            try:
                self._menu_sound.volume = self.volume
            except Exception:
                pass
        Clock.schedule_interval(self.game.update, 0)   # РёРіСЂР°: РєР°Р¶РґС‹Р№ РєР°РґСЂ
        Clock.schedule_interval(self.menu.update, 0)   # РјРµРЅСЋ: РЅР°РІРµРґРµРЅРёРµ
        self.show_menu()
        return self.root_w

    def _settings_path(self):
        return os.path.join(os.path.dirname(os.path.abspath(__file__)), 'settings.json')

    def _load_volume(self, default=0.8):
        try:
            with open(self._settings_path(), 'r', encoding='utf-8') as f:
                data = json.load(f)
            vol = float(data.get('volume', default))
            return max(0.0, min(1.0, vol))
        except Exception:
            return float(default)

    def _save_volume(self):
        try:
            path = self._settings_path()
            data = {}
            if os.path.exists(path):
                try:
                    with open(path, 'r', encoding='utf-8') as f:
                        data = json.load(f) or {}
                except Exception:
                    data = {}
            if not isinstance(data, dict):
                data = {}
            data['volume'] = round(float(self.volume), 4)
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False)
        except Exception:
            pass
        return self.root_w

    def on_play(self):
        """Toggle playback state and update Play button text."""
        if self._sound is None:
            print('[SoundGrip] No sound loaded')
            return
        if self._sound.state == 'play':
            self._sound.pause()
            self.ids.play_button.text = 'Play'
        else:
            self._sound.play()
            self.ids.play_button.text = 'Pause'

    def on_volume(self, value=None):
        """Apply the slider value to the audio source volume."""
        if self._sound is None:
            print('[SoundGrip] No sound loaded')
            return
        # Get volume from slider if provided, otherwise use the class volume attribute
        vol = value if value is not None else self.volume
        vol = max(0.0, min(1.0, float(vol)))
        self._sound.volume = vol
        if self._vol_lbl is not None:
            self._vol_lbl.text = 'Р“Р РћРњРљРћРЎРўР¬: %d%%' % round(vol * 100)

    def on_speed(self, value=None):
        """Adjust playback speed based on the speed slider."""
        if self._sound is None:
            print('[SoundGrip] No sound loaded')
            return
        # Get speed from slider if provided, otherwise use default
        speed = value if value is not None else 1.0
        # Kivy SoundLoader uses playback_rate for speed control
        self._sound.playback_rate = max(0.5, min(2.0, float(speed)))

    # --- РїРµСЂРµРєР»СЋС‡РµРЅРёРµ СЌРєСЂР°РЅРѕРІ -------------------------------------------------
    def show_menu(self):
        """Р’РµСЂРЅСѓС‚СЊСЃСЏ РІ РјРµРЅСЋ (Esc РёР· РїР°СѓР·С‹, РєРѕРЅРµС† С‚СЂРµРєР°, РІС‹С…РѕРґ РёР· РёРіСЂС‹)."""
        self.game.exit_effects()            # СѓР±СЂР°С‚СЊ РґРµРјРѕ-РІРёС‚СЂРёРЅСѓ, РµСЃР»Рё Р±С‹Р»Р°
        self.game.stop_playback()
        self.game._clear_end()              # СѓР±СЂР°С‚СЊ РЅР°РґРїРёСЃРё С„РёРЅРёС€Р° (СЃС‡С‘С‚, Р¤РРќРРЁ, вЂ¦)
        self.game.active = False
        self._play_menu_music()             # РјСѓР·С‹РєР° РјРµРЅСЋ РїРѕ РєСЂСѓРіСѓ
        # РЎРєСЂС‹С‚СЊ РёРіСЂРѕРІРѕР№ HUD (РѕС‡РєРё + Р±Р°СЂ INCREDIBLE) РІ РјРµРЅСЋ
        try:
            self.game._bar_w.opacity = 0
            self.game._score_lbl.opacity = 0
        except Exception:
            pass
        if self.game.parent is self.root_w:
            self.root_w.remove_widget(self.game)
        if self.menu.parent is None:
            self.root_w.add_widget(self.menu)
        self.menu.size = Window.size
        self.menu.pos = (0, 0)
        self.menu.show(self.track)
        self.menu.set_volume(self.volume)
        # Свежая статистика после игры — обновить цифры в карточке карусели
        if getattr(self.menu, '_track_carousel', None) is not None:
            self.menu._track_carousel.refresh_stats()

    def _finish_to_track_select(self):
        """Вернуться из игры в меню выбора уровня (menu.mode = 'tracks')."""
        self.game.exit_effects()
        self.game.stop_playback()
        self.game._clear_end()
        self.game.active = False
        self._play_menu_music()
        try:
            self.game._bar_w.opacity = 0
            self.game._score_lbl.opacity = 0
        except Exception:
            pass
        if self.game.parent is self.root_w:
            self.root_w.remove_widget(self.game)
        if self.menu.parent is None:
            self.root_w.add_widget(self.menu)
        self.menu.mode = 'tracks'
        self.menu.status = self.menu._track_status()
        self.menu._sel = -1
        self.menu.size = Window.size
        self.menu.pos = (0, 0)
        self.menu.rebuild()
        if getattr(self.menu, '_track_carousel', None) is not None:
            self.menu._track_carousel.refresh_stats()
        self.menu.set_volume(self.volume)
        # Активировать меню и снять блокировку касаний, чтобы ввод работал
        # сразу после возврата через кнопку «Выбор уровня» (режим 'tracks' сохраняется).
        self.menu.active = True
        self.menu._touch_lock_until = 0.0

    def start_game(self, track):
        """РќРѕРІР°СЏ РёРіСЂР° / РІС‹Р±СЂР°РЅРЅС‹Р№ С‚СЂРµРє: РєР°СЂС‚Р° РµСЃС‚СЊ -> РёРіСЂР°РµРј, РЅРµС‚ -> СЃРѕР±РµСЂС‘Рј."""
        if track is None:
            return
        self._stop_menu_music()             # СЃС‚РѕРї РјСѓР·С‹РєСѓ РјРµРЅСЋ РїРµСЂРµРґ РёРіСЂРѕР№
        self.track = track
        # РќР• СЃР±СЂР°СЃС‹РІР°РµРј active_shapes Р·РґРµСЃСЊ вЂ” РІС‹Р±РѕСЂ СЌС„С„РµРєС‚РѕРІ РёР· РјРµРЅСЋ
        # РґРѕР»Р¶РµРЅ РїРµСЂРµРЅРѕСЃРёС‚СЊСЃСЏ РІ РіРµР№РјРїР»РµР№. Р”РµС„РѕР»С‚ ['star'] СѓР¶Рµ Р·Р°РґР°РЅ РІ __init__.
        if not track.has_map:
            self.menu.set_status('СЃРѕР·РґР°СЋ РєР°СЂС‚Сѓ: СЃР»СѓС€Р°СЋ С‚СЂРµРє...')
            # РіРµРЅРµСЂР°С†РёСЏ Р±Р»РѕРєРёСЂСѓРµС‚ РїРѕС‚РѕРє -- СЃРЅР°С‡Р°Р»Р° РґР°С‘Рј РєР°РґСЂ РЅР° РѕС‚СЂРёСЃРѕРІРєСѓ
            Clock.schedule_once(lambda _dt: self._prepare_and_play(track), 0.05)
            return
        self._enter_game(track)

    def _prepare_and_play(self, track):
        """Р”РѕСЃС‚СЂРѕРёС‚СЊ РєР°СЂС‚Сѓ С‚СЂРµРєР° (РѕС„Р»Р°Р№РЅ-Р°РЅР°Р»РёР·) Рё РІРѕР№С‚Рё РІ РёРіСЂСѓ."""
        try:
            _data, state = tracklib.ensure_map(track,
                                               status=self.menu.set_status)
        except Exception as e:                  # noqa: BLE001 -- РЅРµ СЂРѕРЅСЏРµРј
            state = 'РѕС€РёР±РєР°: %s' % e
        self.menu.set_status('РєР°СЂС‚Р°: %s' % state)
        self._enter_game(track)

    def _enter_game(self, track):
        """РџРѕРєР°Р·Р°С‚СЊ РёРіСЂРѕРІРѕРµ РїРѕР»Рµ Рё Р·Р°РїСѓСЃС‚РёС‚СЊ С‚СЂРµРє."""
        self.menu.hide()
        if self.menu.parent is self.root_w:
            self.root_w.remove_widget(self.menu)
        if self.game.parent is None:
            self.root_w.add_widget(self.game)
        self.game.active = True
        # РџРѕРєР°Р·Р°С‚СЊ РёРіСЂРѕРІРѕР№ HUD (РѕС‡РєРё + Р±Р°СЂ INCREDIBLE) РїСЂРё СЃС‚Р°СЂС‚Рµ СѓСЂРѕРІРЅСЏ
        try:
            self.game._bar_w.opacity = 1
            self.game._score_lbl.opacity = 1
        except Exception:
            pass
        self.game.load_track(track)
        self.game.spawn_mode = getattr(self, 'spawn_mode', 'auto')
        self.game.start_track()

    def start_effects(self, kind='both'):
        """РџСѓРЅРєС‚ РјРµРЅСЋ <Р­С„С„РµРєС‚С‹>: РІРёС‚СЂРёРЅР° С„РёРіСѓСЂ -- РїРѕР»Рµ РґРµРјРѕ РџРћР” РјРµРЅСЋ.

        РњРµРЅСЋ СЃ С‡РµРєР±РѕРєРєР°РјРё РћРЎРўРђРЃРўРЎРЇ РЅР° СЌРєСЂР°РЅРµ (Рё РїРµСЂРµС…РІР°С‚С‹РІР°РµС‚ РІРІРѕРґ), Р° РїРѕР»Рµ
        GameWidget РїРѕРєР°Р·С‹РІР°РµС‚ РІСЂР°С‰Р°СЋС‰СѓСЋСЃСЏ РґРµРјРѕ-С„РёРіСѓСЂСѓ СЃРїСЂР°РІР°. РћР±Р° РІРёРґР¶РµС‚Р°
        Р»РµР¶Р°С‚ РІ root_w, menu -- РїРѕСЃР»РµРґРЅРёР№ (РїРѕРІРµСЂС…), РїРѕСЌС‚РѕРјСѓ РѕРЅ СЃРІРµСЂС…Сѓ.
        """
        # СѓР±СЂР°С‚СЊ РЅР°РґРїРёСЃРё С„РёРЅРёС€Р°, РµСЃР»Рё РѕРЅРё РѕСЃС‚Р°Р»РёСЃСЊ РЅР° СЌРєСЂР°РЅРµ
        self.game._clear_end()
        # РїРѕРєР°Р·Р°С‚СЊ РїРѕР»Рµ (РІРёС‚СЂРёРЅСѓ) РїРѕРґ РјРµРЅСЋ
        if self.game.parent is None:
            self.root_w.add_widget(self.game)
        self.game.active = False          # РІРІРѕРґ Сѓ РјРµРЅСЋ; РїРѕР»Рµ С‚РѕР»СЊРєРѕ СЂРёСЃСѓРµС‚ РґРµРјРѕ
        self.game.enter_effects(kind)     # state='effects' + РґРµРјРѕ-С„РёРіСѓСЂР° РЅСѓР¶РЅРѕРіРѕ С‚РёРїР°
        # РјРµРЅСЋ -- РѕР±СЏР·Р°С‚РµР»СЊРЅРѕ РїРѕРІРµСЂС… РїРѕР»СЏ (РїРѕСЃР»РµРґРЅРёРј РІ root_w)
        if self.menu.parent is None:
            self.root_w.add_widget(self.menu)
        else:
            self.root_w.remove_widget(self.menu)
            self.root_w.add_widget(self.menu)
        self.menu.active = True
        self.menu.show_effects(kind)
        # --- РЎРРќРҐР РћРќРР—РђР¦РРЇ: Р°РєС‚РёРІРЅС‹Рµ С„РёРіСѓСЂС‹ РёРіСЂС‹ <-> С‡РµРєР±РѕРєСЃС‹ РјРµРЅСЋ ---
        # Р±РµР· СЌС‚РѕРіРѕ Р±РёРЅРґС‹ СЌС„С„РµРєС‚РѕРІ РЅРµ СЂР°Р±РѕС‚Р°СЋС‚: РІ РёРіСЂРµ РІСЃРµРіРґР° Р»РµС‚СЏС‚ С‚РѕР»СЊРєРѕ СЃС„РµСЂС‹
        for k in ('star', 'cube', 'water'):
            self.game.set_shape_active(k, self.menu._fx_active.get(k, False))

    def exit_effects(self):
        """РћС‡РёСЃС‚РёС‚СЊ РґРµРјРѕ-РїРѕР»Рµ СЌС„С„РµРєС‚РѕРІ РїСЂРё РІРѕР·РІСЂР°С‚Рµ РёР· РјРµРЅСЋ.

        Р’С‹Р·С‹РІР°РµС‚СЃСЏ РёР· menu.back() С‡РµСЂРµР· on_exit_effects.
        РЈР±РёСЂР°РµС‚ GameWidget РёР· root_w Рё СЃР±СЂР°СЃС‹РІР°РµС‚ РґРµРјРѕ-СЃРѕСЃС‚РѕСЏРЅРёРµ РіСЂР°РЅРёС†/С„РёРіСѓСЂ,
        С‡С‚РѕР±С‹ В«Р·РµР»С‘РЅС‹Р№ РєСѓР±-РїСЂРёР·СЂР°РєВ» РёСЃС‡РµР·. РњРµРЅСЋ РѕСЃС‚Р°С‘С‚СЃСЏ РЅР° СЌРєСЂР°РЅРµ.
        """
        self.game.exit_effects()
        if self.game.parent is self.root_w:
            self.root_w.remove_widget(self.game)

    def set_volume(self, v):
        """Р“СЂРѕРјРєРѕСЃС‚СЊ РёР· РјРµРЅСЋ <Р—РІСѓРє> вЂ” РјРіРЅРѕРІРµРЅРЅРѕ РїСЂРёРјРµРЅСЏРµС‚СЃСЏ Рє РёРіСЂРѕРІРѕРјСѓ С‚СЂРµРєСѓ
        Рё Рє Р·Р°С†РёРєР»РµРЅРЅРѕР№ РјСѓР·С‹РєРµ РјРµРЅСЋ (РµСЃР»Рё СЃРµР№С‡Р°СЃ РёРіСЂР°РµС‚)."""
        self.volume = max(0.0, min(1.0, float(v)))
        self.game.set_volume(self.volume)
        if self._menu_sound is not None:
            try:
                self._menu_sound.volume = self.volume
            except Exception:  # noqa: BLE001
                pass
        self._save_volume()

    # --- РєРѕР»Р±СЌРєРё РёР· РјРµРЅСЋ: Р·Р°РґРµСЂР¶РєР° Р·РІСѓРєР° / РјР°СЃС€С‚Р°Р± / РІС…РѕРґ РІ СЌРєСЂР°РЅ РјР°СЃС€С‚Р°Р±Р° ---
    def _on_offset_change(self, ms):
        """РЎРѕС…СЂР°РЅСЏРµС‚ СЃРјРµС‰РµРЅРёРµ Р·Р°РґРµСЂР¶РєРё Р·РІСѓРєР° (РјСЃ -> СЃРµРєСѓРЅРґС‹) РёР· РјРµРЅСЋ."""
        self.audio_offset_sec = ms / 1000.0
        self.game.audio_offset_sec = ms / 1000.0

    def _on_scale_change(self, pct):
        """РЎРѕС…СЂР°РЅСЏРµС‚ РјРЅРѕР¶РёС‚РµР»СЊ СЂР°РґРёСѓСЃР° С„РёРіСѓСЂ РёР· РјРµРЅСЋ РјР°СЃС€С‚Р°Р±Р°."""
        mult = 1.0 + (pct / 100.0)
        self.user_scale_mult = mult
        self.game.user_scale_mult = mult
        demo = self.game._demos.get('star')
        if demo is not None:
            demo._scale_mult = mult

    def _on_spawn_mode_change(self, mode):
        """Сохранить выбранный режим спавна и передать его в GameWidget."""
        self.spawn_mode = mode
        if getattr(self, 'game', None) is not None:
            self.game.spawn_mode = mode

    def set_difficulty(self, diff):
        """Сохранить сложность и передать её в GameWidget.

        Трек здесь не загружается — он подгрузится один раз при нажатии
        кнопки «ИГРАТЬ», чтобы не сбивать музыку меню и не вешать окно.
        """
        self.progress.set_difficulty(diff)
        if getattr(self, 'game', None) is not None:
            self.game.difficulty = diff

    def _on_scale_mode(self, entering):
        """РџРѕРєР°Р·С‹РІР°РµС‚/СЃРєСЂС‹РІР°РµС‚ РґРµРјРѕ-СЃС„РµСЂСѓ-Р·РІРµР·РґСѓ РІ РїСЂР°РІРѕР№ С‡Р°СЃС‚Рё СЌРєСЂР°РЅР°
        РїСЂРё РІС…РѕРґРµ/РІС‹С…РѕРґРµ РёР· СЌРєСЂР°РЅР° РЅР°СЃС‚СЂРѕР№РєРё РјР°СЃС€С‚Р°Р±Р° (С‡РµСЂРµР· enter/exit_effects)."""
        if entering:
            self._in_scale_mode = True
            # РїРѕРєР°Р·Р°С‚СЊ РёРіСЂРѕРІРѕРµ РїРѕР»Рµ РїРѕРґ РјРµРЅСЋ (РєР°Рє РІ on_effects)
            if self.game.parent is not self.root_w:
                self.root_w.add_widget(self.game)
            # menu вЂ” РѕР±СЏР·Р°С‚РµР»СЊРЅРѕ РїРѕРІРµСЂС… РїРѕР»СЏ
            self.root_w.remove_widget(self.menu)
            self.root_w.add_widget(self.menu)
            self.game._in_scale_mode = True
            self.game.user_scale_mult = getattr(self, 'user_scale_mult', 1.0)
            self.game.show_effects('star')
        else:
            self.game._in_scale_mode = False
            self.exit_effects()

    # --- РјСѓР·С‹РєР° РјРµРЅСЋ (РіР»Р°РІРЅРѕРµ РјРµРЅСЋ + РїР°СѓР·Р°), Р·Р°С†РёРєР»РµРЅРЅР°СЏ -----------------------
    def _play_menu_music(self):
        """Р—Р°РїСѓС‚РёС‚СЊ С‚СЂРµРє РјРµРЅСЋ РїРѕ РєСЂСѓРіСѓ.

        На ПК (platform != 'android') трек идёт через pygame.mixer.music
        (audio_engine.load_pc_sound) — в меню играет только одна дорожка
        songs/paragonx9-deflection_mini.mp3 без дублей Kivy SoundLoader.
        """

        if time.monotonic() < self._menu_music_lock_until:
            return

        self._menu_music_lock_until = time.monotonic() + 0.5

        menu_song = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'songs', 'paragonx9-deflection_mini.mp3')
        menu_music_path = menu_song
        if not os.path.exists(menu_music_path):
            print('[MENU] С‚СЂРµРє РјРµРЅСЋ РЅРµ РЅР°Р№РґРµРЅ: %s' % menu_music_path)
            return

        if self._menu_sound is not None and self._menu_sound.state == 'play':
            self._menu_sound.volume = self.volume
            return

        if platform != 'android':
            # Только pygame.mixer.music: одна дорожка, без дублирующего Kivy SoundLoader.
            try:
                from audio_engine import load_pc_sound
                self._menu_sound = load_pc_sound(menu_song, channel_idx=0)
                if self._menu_sound is None:
                    print('[MENU] РЅРµ СѓРґР°Р»РѕСЃСЊ Р·Р°РіСЂСѓР·РёС‚СЊ РјСѓР·С‹РєСѓ РјРµРЅСЋ: %s' % MENU_TRACK)
                    return
                self._menu_sound.loop = True
                self._menu_sound.volume = self.volume
                self._menu_sound.play()
                self._menu_music_playing = True
                Clock.unschedule(self._check_menu_music_loop)
                Clock.schedule_interval(self._check_menu_music_loop, 0.5)
                print('[MENU] РјСѓР·С‹РєР° РјРµРЅСЋ (Pygame mixer.music): %s' % MENU_TRACK)
            except Exception as e:  # noqa: BLE001
                print('[MENU] РЅРµ СѓРґР°Р»РѕСЃСЊ Р·Р°РіСЂСѓР·РёС‚СЊ РјСѓР·С‹РєСѓ РјРµРЅСЋ: %s' % e)
                self._menu_sound = None
            return

        # Android — через Kivy SoundLoader (без изменений).
        if self._menu_sound is None:
            try:
                from kivy.core.audio import SoundLoader
                self._menu_sound = SoundLoader.load(menu_music_path)
            except Exception as e:  # noqa: BLE001
                print('[MENU] РЅРµ СѓРґР°Р»РѕСЃСЊ Р·Р°РіСЂСѓР·РёС‚СЊ РјСѓР·С‹РєСѓ РјРµРЅСЋ: %s' % e)
                self._menu_sound = None
                return
            if self._menu_sound is None:
                print('[MENU] РЅРµ СѓРґР°Р»РѕСЃСЊ Р·Р°РіСЂСѓР·РёС‚СЊ РјСѓР·С‹РєСѓ РјРµРЅСЋ: %s' % MENU_TRACK)
                return
        try:
            self._menu_sound.volume = self.volume
            self._menu_sound.play()
            self._menu_music_playing = True
            Clock.unschedule(self._check_menu_music_loop)
            Clock.schedule_interval(self._check_menu_music_loop, 0.5)
            print('[MENU] РјСѓР·С‹РєР° РјРµРЅСЋ (С†РёРєР», Kivy Sound): %s' % MENU_TRACK)
        except Exception as e:  # noqa: BLE001
            print('[MENU] РЅРµ СѓРґР°Р»РѕСЃСЊ Р·Р°РїСѓС‚РёС‚СЊ РјСѓР·С‹РєСѓ РјРµРЅСЋ: %s' % e)

    def _check_menu_music_loop(self, dt):
        """РџРѕРґРґРµСЂР¶Р°С‚СЊ Р·Р°С†РёРєР»РёРІР°РЅРёРµ РјРµРЅСЋ: РµСЃР»Рё С‚СЂРµРє РґРѕР»Р¶РµРЅ РёРіСЂР°С‚СЊ, РЅРѕ РјРѕР»С‡РёС‚ вЂ” РїРµСЂРµР·Р°РїСѓСЃС‚РёС‚СЊ."""
        if not self._menu_music_playing:
            return
        if self._menu_sound is not None and self._menu_sound.state != 'play':
            self._play_menu_music()

    def _stop_menu_music(self):
        """РћСЃС‚Р°РЅРѕРІРёС‚СЊ РјСѓР·С‹РєСѓ РјРµРЅСЋ."""
        self._menu_music_playing = False
        Clock.unschedule(self._check_menu_music_loop)
        try:
            if self._menu_sound is not None:
                self._menu_sound.stop()
                self._menu_sound = None
        except Exception:  # noqa: BLE001
            pass
