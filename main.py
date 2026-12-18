import os
try:
    from audio_engine import ensure_mixer
    ensure_mixer()
except Exception as _ae:
    print('[AudioEngine] early init warn:', _ae)
# -*- coding: utf-8 -*-
"""SoundGrip -- Fruit Ninja-РІР°Р№Р±: СЃС„РµСЂС‹-РЅРѕС‚С‹ РІ С‚Р°РєС‚ РјСѓР·С‹РєРё.

РљР°Р¶РґРѕР№ РЅРѕС‚Рµ РєР°СЂС‚С‹ (kick/snare/onset) СЃРѕРѕС‚РІРµС‚СЃС‚РІСѓРµС‚ РЎР¤Р•Р Рђ-Р·РІРµР·РґР°: Р°РїРµРєСЃ РµС‘
РґСѓРіРё РїСЂРёС…РѕРґРёС‚СЃСЏ Р РћР’РќРћ РЅР° Р±РёС‚ РЅРѕС‚С‹, РїРѕСЌС‚РѕРјСѓ РїРѕ СЃР»СѓС…Сѓ РїРѕРїР°РґР°С‚СЊ РµСЃС‚РµСЃС‚РІРµРЅРЅРѕ.

Р”РРќРђРњРР§Р•РЎРљРР™ Р РђР—Р“РћРќ РїРѕ РїСЂРѕРіСЂРµСЃСЃСѓ С‚СЂРµРєР°:
  * РЅР°С‡Р°Р»Рѕ  -- С€Р°СЂС‹ РїРѕРґР±СЂР°СЃС‹РІР°РµС‚ РЎРќРР—РЈ, РёС… РЅРµРјРЅРѕРіРѕ (С‡Р°СЃС‚СЊ РЅРѕС‚ РїСЂРѕРїСѓСЃРєР°РµРј);
  * СЃРµСЂРµРґРёРЅР° -- РїР»РѕС‚РЅРѕСЃС‚СЊ СЂР°СЃС‚С‘С‚, РїРѕРґРєР»СЋС‡Р°СЋС‚СЃСЏ Р‘РћРљРћР’Р«Р• РґСѓРіРё С‡РµСЂРµР· СЌРєСЂР°РЅ;
  * С„РёРЅР°Р»   -- РµС‰С‘ Рё РїР°РґРµРЅРёРµ РЎР’Р•Р РҐРЈ Р’РќРР—. РўР°РєС‚ Рё СЂРёС‚Рј СЃРѕС…СЂР°РЅСЏСЋС‚СЃСЏ РІСЃРµРіРґР°.
Р РµР·Р°С‚СЊ РјРѕР¶РЅРѕ РІ Р»СЋР±РѕР№ С‚РѕС‡РєРµ РґСѓРіРё, РїРѕРєР° СЃС„РµСЂР° РІРёРґРЅР°. Р Р°Р·СЂРµР· -- РІСЃРїС‹С€РєР° + РєРѕР»СЊС†Рѕ
Genesis, СЃС„РµСЂР° СЂР°Р·Р»РµС‚Р°РµС‚СЃСЏ РЅР° Р”Р’Р• РїРѕР»РѕРІРёРЅРєРё СЃРІРѕРµРіРѕ С†РІРµС‚Р°. РќРµ СЃСЂРµР·Р°Р» -- СЃС„РµСЂР°
СѓС…РѕРґРёС‚ Р·Р° СЌРєСЂР°РЅ Р¦Р•Р›РћР™.

Р—Р°РїСѓСЃРє: python main.py [--offset=0.08]
РљР»Р°РІРёС€Рё: РєР»РёРє/РџСЂРѕР±РµР» -- СЃС‚Р°СЂС‚, Esc -- РїР°СѓР·Р°,
         [ / ] -- РїРѕРґСЃС‚СЂРѕР№РєР° СЃРёРЅС…СЂРѕРЅР° Р·РІСѓРєР° (+/-10 РјСЃ), Z / X -- СЂР°Р·СЂРµР·.
"""
import json
import math
import os
import random
import sys
import ctypes
import time

os.environ.setdefault('KIVY_NO_ARGS', '1')

from kivy.config import Config
Config.set('graphics', 'maxfps', '0')   # СЂРµРЅРґРµСЂ РЅР° С‡Р°СЃС‚РѕС‚Рµ РјРѕРЅРёС‚РѕСЂР° (vsync)
from kivy.core.window import Window
from progress_store import ProgressStore, apply_display_mode
from kivy.utils import platform

# На ПК применить сохранённый режим экрана (по умолчанию — полный экран).
if platform != 'android':
    apply_display_mode(ProgressStore().get_display_mode())
from kivy.uix.label import Label

# jnius РґРѕСЃС‚СѓРїРµРЅ С‚РѕР»СЊРєРѕ РЅР° Android (python-for-android); РЅР° РџРљ РёРјРїРѕСЂС‚ СѓРїР°РґС‘С‚ вЂ” С‚РёС…Рѕ РїСЂРѕРїСѓСЃРєР°РµРј.
try:
    from jnius import autoclass as _jnius_autoclass
except Exception:                       # noqa: BLE001
    _jnius_autoclass = None


from android_audio import _AndroidMediaPlayerSound


from constants import *

from stream_spawner import StreamSpawner, STREAM_STAR_RGB
from constants import _sc

from entities import (_sstep, pick_figure, roll_cube_grid, figure_rgb,
                      _sphere_rgb, _seg_circle_dist, FlySphere,
                      NEUTRON_RGB, NEUTRON_DIRS)

from patterns import FlowDirector


from effects_showcase import EffectsShowcaseMixin


# РљСЂР°СЃРЅС‹Рµ РєСЂСѓР¶РєРё-РѕС‚РїРµС‡Р°С‚РєРё РѕС‚ РџРљРњ -- СЌС‚Рѕ СЌРјСѓР»СЏС†РёСЏ РјСѓР»СЊС‚РёС‚Р°С‡Р° РѕС‚ РјС‹С€РёРЅРѕРіРѕ
# РїСЂРѕРІР°Р№РґРµСЂР° Kivy. РћС‚РєР»СЋС‡Р°РµРј РµС‘: multitouch_on_demand, С‚.Рµ. С‚РѕС‡РєРё РїРѕСЏРІСЏС‚СЃСЏ
# С‚РѕР»СЊРєРѕ РµСЃР»Рё РџРљРњ РґРµСЂР¶Р°С‚СЊ (Рё С‚РѕРіРґР° Kivy СЃР°Рј РёС… СЃРїСЂСЏС‡РµС‚), Р° РЅРµ РЅР° РєР°Р¶РґС‹Р№ РєР»РёРє.
# РЎС‚СЂРѕРєР° РћР‘РЇР—РђРўР•Р›Р¬РќРћ РґРѕ Р»СЋР±РѕРіРѕ РёРјРїРѕСЂС‚Р° Window/App -- РєРѕРЅС„РёРі С‡РёС‚Р°РµС‚СЃСЏ РѕРґРёРЅ СЂР°Р·
# РїСЂРё РёРЅРёС†РёР°Р»РёР·Р°С†РёРё РіСЂР°С„РёС‡РµСЃРєРѕРіРѕ РґРІРёР¶РєР°, РїРѕР·Р¶Рµ РѕРЅ СѓР¶Рµ РЅРµ РїСЂРёРјРµРЅСЏРµС‚СЃСЏ.
Config.set('input', 'mouse', 'mouse,multitouch_on_demand')


from kivy.app import App
from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.window import Window

import wave
import struct
import tempfile
import numpy as np
from kivy.core.text import Label as CoreLabel
from kivy.graphics import (Color, InstructionGroup, Line, Mesh, PopMatrix, PushMatrix, Quad, Rectangle,
                           RenderContext, RoundedRectangle, Rotate, Scale, Triangle, Translate)
from kivy.properties import ListProperty, NumericProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.slider import Slider
from kivy.uix.switch import Switch
from kivy.uix.widget import Widget
from effects import (FinishBlackHoleEffect, HyperspaceBgEffect, ParticleFx,
                     SHAPE_CUBE_WIRE, SHAPE_GENESIS_STAR, SHAPE_FLASH, SHAPE_WATER,
                     STAR_CUSTOM, WATER)
from menu import MenuWidget, COL_NEON_CYAN, COL_NEON_SUBTLE, _click_play
try:
    import tracks as tracklib
except ImportError:
    tracklib = None

from game_ui import BevelLabel, PerfectBar, PauseMenuItem, PauseMenu

from game_hud import GameHudMixin
from game_audio_pause import GameAudioPauseMixin

# --- Р°СѓРґРёРѕ-РїСЂРѕРІР°Р№РґРµСЂС‹ -----------------------------------------------------------
# SDL2 (РІСЃС‚СЂРѕРµРЅ) РќР• РїРѕРґРґРµСЂР¶РёРІР°РµС‚ seek() РґР»СЏ mp3 вЂ” СЌС‚Рѕ РёР·РІРµСЃС‚РЅРѕРµ РѕРіСЂР°РЅРёС‡РµРЅРёРµ Kivy
# (СЃРј. https://github.com/kivy/kivy/issues/4139, СЃС‚Р°С‚СѓСЃ "Not Planned").
# fffpyplayer РїРѕРґРґРµСЂР¶РёРІР°РµС‚ seek РґР»СЏ mp3, РЅРѕ С‚СЂРµР±СѓРµС‚ СѓСЃС‚Р°РЅРѕРІРєРё РїР°РєРµС‚Р° ffpyplayer
# (Рё РґРѕР±Р°РІР»РµРЅРёСЏ РІ buildozer.spec РґР»СЏ Android APK).
try:                                   # noqa: WPS433
    from kivy.core.audio.audio_ffpyplayer import SoundFFPy  # noqa: F401
    _FFPY_AVAILABLE = True
except Exception:                      # noqa: BLE001, WPS433
    _FFPY_AVAILABLE = False

def _map_from_argv():
    """РљР°СЂС‚Р° РёР· CLI: python main.py --map=backinblack."""
    args = sys.argv[1:]
    for i, arg in enumerate(args):
        if arg == '--map' and i + 1 < len(args):
            return args[i + 1]
        if arg.startswith('--map='):
            return arg.split('=', 1)[1]
    return 'backinblack'


def _offset_from_argv():
    """Р›Р°С‚РµРЅС‚РЅРѕСЃС‚СЊ Р·РІСѓРєР° РёР· CLI: python main.py --offset=0.08 (СЃРµРє)."""
    for arg in sys.argv[1:]:
        if arg.startswith('--offset='):
            try:
                return max(0.0, float(arg.split('=', 1)[1]))
            except ValueError:
                break
    return DEFAULT_AUDIO_OFFSET


def load_map(name):
    """JSON РєР°СЂС‚С‹ Р¦Р•Р›РРљРћРњ: РєР°Р¶РґР°СЏ РЅРѕС‚Р° С‚СЂРµРєР° = РєСЂСѓР¶РѕРє. РќРµС‚ С„Р°Р№Р»Р° -- РґРµРјРѕ."""
    path = os.path.join(MAPS_DIR, name + '.json')
    if not os.path.exists(path):
        for alt in (name.replace('-', '_'), name.replace('_', '-')):
            cand = os.path.join(MAPS_DIR, alt + '.json')
            if os.path.exists(cand):
                path = cand
                break
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
        notes = list(data.get('notes', []))
        notes.sort(key=lambda n: n['t'])
        data['notes'] = notes
        return data
    print('[SoundGrip] РєР°СЂС‚Р° %s РЅРµ РЅР°Р№РґРµРЅР° (%s) -- РґРµРјРѕ-РєР°СЂС‚Р° (РЅРѕС‚Р° 0.5СЃ)'
          % (name, path))
    notes = [{'t': round(t, 3), 'kind': 'kick', 'hue': 0.55}
             for t in [1.0 + i * 0.5 for i in range(58)]]
    return {'name': name, 'song': None, 'duration': 30.0, 'notes': notes}


def _sound_path_for(name):
    song = SONGS.get(name)
    if song:
        p = os.path.join(BASE_DIR, song)
        if os.path.exists(p):
            return p
    return None


def _track_for_map(name=None):
    """РўСЂРµРє РёР· РїР°РїРєРё РёРіСЂС‹ РґР»СЏ РєР°СЂС‚С‹ (CLI --map=..., С‚РµСЃС‚С‹).

    РќРµС‚ РїРѕРґС…РѕРґСЏС‰РµРіРѕ С‚СЂРµРєР° -- None: РёРіСЂР° СѓР№РґС‘С‚ РЅР° Р·Р°РїР°СЃРЅРѕР№ РїСѓС‚СЊ (WAV РёР· SONGS).
    """
    try:
        found = tracklib.list_tracks()
    except Exception:                    # noqa: BLE001 -- РёРіСЂР° РІР°Р¶РЅРµРµ
        return None
    if not found:
        return None
    if name:
        for t in found:
            if t.map_name == name:
                return t
    return found[0]


class GameWidget(GameAudioPauseMixin, GameHudMixin, EffectsShowcaseMixin, FloatLayout):
    """РРіСЂРѕРІРѕРµ РїРѕР»Рµ: РєРёРє-РЅРѕС‚С‹ РёР· JSON, С‚Р°Рї, СЃС„РµСЂС‹ Genesis, HUD."""

    def __init__(self, map_name=None, track=None, volume=0.8,
                 on_menu=None, progress=None, **kwargs):
        super().__init__(**kwargs)

        # --- С‚Рѕ, С‡РµРј СѓРїСЂР°РІР»СЏРµС‚ РїСЂРёР»РѕР¶РµРЅРёРµ (РјРµРЅСЋ) ---
        self.active = True          # False, РїРѕРєР° РѕС‚РєСЂС‹С‚Рѕ РјРµРЅСЋ
        self.on_menu = on_menu      # Esc РІ РїР°СѓР·Рµ -> РІРµСЂРЅСѓС‚СЊСЃСЏ РІ РјРµРЅСЋ
        self.is_paused = False      # РѕС‚РєСЂС‹С‚Рѕ Р»Рё РѕРєРЅРѕ РїР°СѓР·С‹ (Esc)
        self._pause_menu = None     # РІРёРґР¶РµС‚ РѕРєРЅР° РїР°СѓР·С‹ (СЃРѕР·РґР°С‘С‚СЃСЏ Р»РµРЅРёРІРѕ)
        self.volume = max(0.0, min(1.0, float(volume)))

        self.progress = progress
        if self.progress is None:
            from kivy.app import App
            from progress_store import ProgressStore
            app = App.get_running_app()
            self.progress = getattr(app, 'progress', None) or ProgressStore()
        self.difficulty = self.progress.get_difficulty() if self.progress else 'easy'
        self._attempt_recorded = False

        # --- С‚СЂРµРє: РєР°СЂС‚Р° РЅРѕС‚ + Р·РІСѓРє (Р°СѓРґРёРѕ-С‡Р°СЃС‹ = get_pos) ---
        self.track = None
        self.map_data = {}
        self.level_timeline = self.map_data.get('timeline')
        self._flow_dir = FlowDirector(timeline=self.level_timeline)
        self.map_name = map_name or ''
        self.track_title = ''
        self._map_notes = []
        self._stream_spawner = StreamSpawner()
        self._stream_active = False     # активна ли сейчас фаза потоковых рядов
        self._idx = 0                   # СѓРєР°Р·Р°С‚РµР»СЊ СЃРїР°РІРЅР° РїРѕ JSON
        # --- Р¶РµСЃС‚РєР°СЏ С‚Р°Р№Рј-СЃРµС‚РєР° (tick-based) --------------------------------
        self.bpm = 162.35
        self.beat_duration = 60.0 / self.bpm          # ~0.36957 СЃ (1 Р±РёС‚)
        self.tick_duration = self.beat_duration / 2.0 # ~0.18478 СЃ (1 РїРѕР»СѓР±РёС‚)
        self.start_timestamp = 0.0                    # С‚РѕС‡РєР° РѕС‚СЃС‡РµС‚Р° game_time
        self.note_pointer = 0                         # СѓРєР°Р·Р°С‚РµР»СЊ РїРѕ level_notes
        self.ahead_seconds = 0.0                      # РІСЂРµРјСЏ СѓРїСЂРµР¶РґРµРЅРёСЏ СЃРїР°РІРЅР° (СЃ)
        self.ahead_ticks = 0.0                        # С‚Рѕ Р¶Рµ РІ С‚РёРєР°С…
        self.level_notes = []                         # notas СЃ РїРѕР»РµРј "tick"
        self._sound = None
        self._song_path = None          # РїСѓС‚СЊ С‚СЂРµРєР° РґР»СЏ РџРћР›РќРћР™ РїРµСЂРµР·Р°РіСЂСѓР·РєРё
        self._seek_supported = False    # РїРѕРґРґРµСЂР¶РёРІР°РµС‚ Р»Рё С‚РµРєСѓС‰РёР№ РїСЂРѕРІР°Р№РґРµСЂ seek()
        self.real_duration = 0.0        # СЂРµР°Р»СЊРЅР°СЏ РґР»РёРЅР° Р°СѓРґРёРѕС„Р°Р№Р»Р° СЃ РґРёСЃРєР° (СЃ)
        self._resume_sync_t = 0.0       # РѕРєРЅРѕ Р¶С‘СЃС‚РєРѕР№ СЃРёРЅС…СЂРѕРЅРёР·Р°С†РёРё Р°СѓРґРёРѕ, СЃ
        self._arm_text = ''             # РїРѕРґСЃРєР°Р·РєР° <РџРћР•РҐРђР›Р...> РїРµСЂРµРґ СЃС‚Р°СЂС‚РѕРј
        self._paused_pos = 0.0
        self.pause_time = 0.0           # РїРѕР·РёС†РёСЏ С‚СЂРµРєР° РїСЂРё РїР°СѓР·Рµ (РґР»СЏ seek)
        self._perf_start = None
        self._audio_offset = _offset_from_argv()
        self.audio_offset_sec = 0.0        # РґРѕРїРѕР»РЅРёС‚РµР»СЊРЅРѕРµ СЃРјРµС‰РµРЅРёРµ РёР· РјРµРЅСЋ (РјСЃ -> СЃ)
        self.user_scale_mult = 1.0         # РјРЅРѕР¶РёС‚РµР»СЊ СЂР°РґРёСѓСЃР° С„РёРіСѓСЂ РёР· РјРµРЅСЋ РјР°СЃС€С‚Р°Р±Р°
        print('[SoundGrip] СЃРёРЅС…СЂРѕРЅ Р·РІСѓРєР°: %+d РјСЃ (РјРµРЅСЏС‚СЊ РєР»Р°РІРёС€Р°РјРё [ / ])'
              % round(self._audio_offset * 1000))

        # --- СЃРѕСЃС‚РѕСЏРЅРёРµ РёРіСЂС‹ ---
        self.state = 'ready'            # ready/playing/paused/ended/effects
        self._cursor_group = None       # кастомный курсор (рисуется на паузе/финише)
        self._score = 0                 # РѕР±С‰РёР№ СЃС‡С‘С‚: +SCORE_PER_CUT Р·Р° С„РёРіСѓСЂСѓ
        self._combo = 0                 # СЃРµСЂРёСЏ РїРѕРїР°РґР°РЅРёР№ РїРѕРґСЂСЏРґ
        self._best_combo = 0
        self._last_cut_rgb = PERFECT_RGB  # С†РІРµС‚ РїРѕСЃР»РµРґРЅРµР№ СЃР±РёС‚РѕР№ С„РёРіСѓСЂС‹
        self.last_perfect_color = PERFECT_RGB  # RGBA-С†РІРµС‚ РЅР°РґРїРёСЃРё PERFECT!
        self._nhit = 0                  # Счётчик успешных средов (срезов)
        self._nmiss = 0                 # РїСЂРѕРїСѓС‰РµРЅРЅС‹С… С„РёРіСѓСЂ Р·Р° С‚СЂРµРє
        self.hp = 100.0                 # Текущее ХП (энергощит), 0..max_hp
        self.max_hp = 100.0             # Максимальное ХП
        self.auto_retry = False         # Автоповтор при смерти (не сбрасывается в reset())
        self._attempt = 0               # Счётчик попыток авто-рестарта
        self._hp_regen_pts = 0          # Очки за срезы, накопленные для регена щита (+20.0 HP за 50 очков)
        self._end_lbls = []             # РЅР°РґРїРёСЃРё С„РёРЅР°Р»СЊРЅРѕР№ РїР°РЅРµР»Рё
        self._end_canvas = []           # РµС‘ Р·Р°С‚РµРјРЅРµРЅРёРµ (РёРЅСЃС‚СЂСѓРєС†РёРё canvas)
        self._end_score_lbl = None      # РєСЂСѓРїРЅС‹Р№ РёС‚РѕРіРѕРІС‹Р№ СЃС‡С‘С‚
        self._finish_t = 0.0            # С‚Р°Р№РјРµСЂ 3-СЃРµРєСѓРЅРґРЅРѕР№ С„РёРЅРёС€РЅРѕР№ РїРѕСЃР»РµРґРѕРІР°С‚РµР»СЊРЅРѕСЃС‚Рё
        self._finish_sfx_played = False # Флаг: звук финиша уже запущен
        self._finish_effect = None      # РІРёРґР¶РµС‚ FinishBlackHoleEffect РІРѕ РІСЂРµРјСЏ С„РёРЅРёС€Р°
        self._end_root = None           # РєРѕРЅС‚РµР№РЅРµСЂ СЃ С‚Р°Р±Р»РёС†РµР№ СЃС‡С‘С‚Р° (РґР»СЏ Р°РЅРёРјР°С†РёРё)
        self._finish_rot = None         # Rotate-РёРЅСЃС‚СЂСѓРєС†РёСЏ РїР°РЅРµР»Рё СЃС‡С‘С‚Р°
        self._finish_scl = None         # Scale-РёРЅСЃС‚СЂСѓРєС†РёСЏ РїР°РЅРµР»Рё СЃС‡С‘С‚Р°
        self._active = []               # Р¶РёРІС‹Рµ FlySphere
        self._flow_dir = FlowDirector(timeline=self.level_timeline)  # геометрический/ритм-спавнер нот
        self.spawn_mode = getattr(self, 'spawn_mode', 'auto')
        self._last_note_t = None
        self._neutron_last_spawn = -999.0   # время последнего спавна НЗ, кд 3.5 с
        self._last_mouse = None         # РїРѕР·РёС†РёСЏ РјС‹С€Рё РїСЂРѕС€Р»РѕРіРѕ РєР°РґСЂР° (СЃРІР°Р№Рї)
        self._touches = {}              # РјСѓР»СЊС‚РёС‚Р°С‡: touch.uid -> {prev, curr} (Android)
        self._cur_now = None            # РёРіСЂРѕРІРѕРµ РІСЂРµРјСЏ РїСЂРѕС€Р»РѕРіРѕ РєР°РґСЂР°
        self._force_figure = None       # 'star'/'cube'/'water' -- С„РѕСЂСЃ (РїСЂРµРІСЊСЋ)
        self._fx_clock = 0.0            # РІРёСЂС‚СѓР°Р»СЊРЅС‹Рµ С‡Р°СЃС‹ РїСЂРµРІСЊСЋ СЌС„С„РµРєС‚РѕРІ
        self._fx_kind = 'both'          # 'star'/'cube'/'water'/'both'
        # Р’Р«Р‘РћР  Р¤РР“РЈР  (СЌРєСЂР°РЅ <Р­С„С„РµРєС‚С‹>): РєР°РєРёРµ С‚РёРїС‹ Р°РєС‚РёРІРЅС‹. РЎРёРЅС…СЂРѕРЅРёР·РёСЂСѓРµС‚СЃСЏ
        # СЃ РјРµРЅСЋ; РІР»РёСЏРµС‚ РЅР° СЃРїР°РІРЅ РІ РёРіСЂРµ (pick_figure) -- Р»РµС‚СЏС‚ С‚РѕР»СЊРєРѕ РІС‹Р±СЂР°РЅРЅС‹Рµ.
        # РџР•Р Р’Р«Р™ Р—РђРҐРћР” Р’ РР“Р РЈ: РІСЃРµРіРґР° РІС‹Р±СЂР°РЅ РўРћР›Р¬РљРћ РѕРґРёРЅ СЌС„С„РµРєС‚ -- СЃС„РµСЂР°-Р·РІРµР·РґР°;
        # РѕСЃС‚Р°Р»СЊРЅС‹Рµ РёРіСЂРѕРє РІРєР»СЋС‡Р°РµС‚ СЃР°Рј С‡РµСЂРµР· С‚СѓРјР±Р»РµСЂС‹ <Р­С„С„РµРєС‚С‹>.
        self.active_shapes = ['star']

        # --- descending color series (10 -> 1, then reset) ---
        self.color_series_limit = 10
        self.color_series_counter = 0
        self.current_series_color = None
        # --- РїСЃРµРІРґРѕ-СЂР°РЅРґРѕРј С†РІРµС‚РѕРІ (Р»РѕРіРёРєР° Dota 2): РёСЃС‚РѕСЂРёСЏ <РєРѕРіРґР° С†РІРµС‚
        # РїРѕСЃР»РµРґРЅРёР№ СЂР°Р· Р·РІСѓС‡Р°Р»>. Р§РµРј Р±РѕР»СЊС€Рµ СЂР°Р·СЂС‹РІ (color_pick_no - last_seen),
        # С‚РµРј РІС‹С€Рµ РїСЂРёРѕСЂРёС‚РµС‚ С†РІРµС‚Р° РїСЂРё СЃР»РµРґСѓСЋС‰РµРј РІС‹Р±РѕСЂРµ.
        self.color_last_seen = {}  # С†РІРµС‚ (tuple) -> РЅРѕРјРµСЂ РїРѕСЃР»РµРґРЅРµРіРѕ РІС‹Р±РѕСЂР°
        self.color_pick_no = 0     # СЃРєРѕР»СЊРєРѕ РќРћР’Р«РҐ С†РІРµС‚РѕРІ РІС‹Р±СЂР°РЅРѕ Р·Р° С‚СЂРµРє
        self._demos = {}                # РґРµРјРѕ-С„РёРіСѓСЂС‹ РІРёС‚СЂРёРЅС‹ (Р­С„С„РµРєС‚С‹): kind -> FlySphere
        self._in_scale_mode = False     # РѕС‚РєСЂС‹С‚ Р»Рё СЌРєСЂР°РЅ В«РњР°СЃС€С‚Р°Р±В» (РґРµРјРѕ-СЃС„РµСЂР° СЃРїСЂР°РІР°)
        # --- Р±Р°СЂ PERFECT-РѕРІ Рё СѓСЃРёР»РµРЅРЅС‹Р№ СЂРµР¶РёРј INCREDIBLE ---------------------
        self._bar = 0.0                # Р·Р°РїРѕР»РЅРµРЅРЅРѕСЃС‚СЊ Р±Р°СЂР°, 0..PERFECT_BAR_N
        self._buff_t = 0.0             # РѕСЃС‚Р°С‚РѕРє INCREDIBLE, СЃ
        self._mult_lbl = None          # РїР»Р°РІР°СЋС‰Р°СЏ РЅР°РґРїРёСЃСЊ СЃРµСЂРёРё (РЅРµ СЂРёСЃСѓРµС‚СЃСЏ)
        self._bar_w = PerfectBar(size_hint=(None, None))   # РЅРµ СЂР°СЃС‚СЏРіРёРІР°С‚СЊ
        self.add_widget(self._bar_w)                       # РїРѕ СЂР°Р·РјРµСЂСѓ СЌРєСЂР°РЅР°

        # --- РћР§РљР СЃРІРµСЂС…Сѓ: СЃС‡С‘С‚ СЂР°СЃС‚С‘С‚ РЅР° SCORE_PER_CUT Р·Р° РєР°Р¶РґСѓСЋ С„РёРіСѓСЂСѓ ------
        self._score_lbl = Label(text='0', font_size=SCORE_FONT, bold=True, italic=True,
                                color=SCORE_RGB, size_hint=(None, None))
        self.add_widget(self._score_lbl)
        self.bind(size=self._layout_bar, pos=self._layout_bar)
        self._layout_bar()

        # --- РїСЂРѕРіСЂРµСЃСЃ-С‚СЂРµРєР°: С‚РѕРЅРєР°СЏ РЅРµРѕРЅРѕРІР°СЏ РїРѕР»РѕСЃРєР° РїРѕ РЅРёР¶РЅРµРјСѓ РєСЂР°СЋ СЌРєСЂР°РЅР° ---
        # Р°РґР°РїС‚РёРІРЅР°СЏ РІС‹СЃРѕС‚Р°, РїСЂРёРІСЏР·РєР° С‚РѕР»СЊРєРѕ Рє self.x / self.y / self.width
        h_bar = max(2.0, _sc(3.5))
        self._pb_ratio = 0.0
        with self.canvas.after:
            Color(1.0, 1.0, 1.0, 0.08)
            self._pb_bg = Rectangle(pos=(self.x, self.y), size=(self.width, h_bar))
            Color(*COL_NEON_CYAN)
            self._pb_fg = Rectangle(pos=(self.x, self.y), size=(0.0, h_bar))

        # --- РЅРµРѕРЅРѕРІР°СЏ С€РµСЃС‚РµСЂС‘РЅРєР° В«РџР°СѓР·Р°В» (РїСЂР°РІС‹Р№ РІРµСЂС…РЅРёР№ СѓРіРѕР») ---------------
        self._gear = Widget(size_hint=(None, None), size=(_sc(32), _sc(32)))
        self._gear_drawings = []   # РёРЅСЃС‚СЂСѓРєС†РёРё С€РµСЃС‚РµСЂС‘РЅРєРё РЅР° canvas.after (РґР»СЏ РѕС‡РёСЃС‚РєРё)
        self.add_widget(self._gear)
        self.bind(size=self._layout_gear, pos=self._layout_gear)

        # --- С„РѕРЅРѕРІР°СЏ РїСЂРѕРіСЂРµСЃСЃРёСЏ РіРёРїРµСЂСЃРєРѕСЂРѕСЃС‚Рё (РЅРёР¶РЅРёР№ СЃР»РѕР№ РёРµСЂР°СЂС…РёРё) ---------
        self._hyperspace = HyperspaceBgEffect(size=self.size, pos=self.pos)
        self.add_widget(self._hyperspace, index=len(self.children))
        self._layout_gear()

        self.fx = ParticleFx(size_hint=(1, 1))
        self.add_widget(self.fx)

        # --- HUD: СЃС‚Р°СЂС‚-РїРѕРґСЃРєР°Р·РєР° (РІ РјРѕРјРµРЅС‚ РёРіСЂС‹ РЅРёС‡РµРіРѕ РЅРµ СЂРёСЃСѓРµРј --        #
        # РёРіСЂР° РЅР°С‡РёРЅР°РµС‚СЃСЏ СЃ РїСѓСЃС‚РѕРіРѕ СЌРєСЂР°РЅР°, РїРѕРєР°Р·С‹РІР°РµРј С‚РѕР»СЊРєРѕ РїРѕР»Рµ)           #

        # РџРѕРґРїРёСЃСЊ СЃРёРЅС…СЂРѕРЅР° (<СЃРёРЅС…СЂРѕРЅ +50 РјСЃ [ / ] -- РїРѕРґСЃС‚СЂРѕР№РєР°>) РЈР‘Р РђРќРђ РїРѕ
        # РїСЂРѕСЃСЊР±Рµ РёРіСЂРѕРєР°: С†РёС„СЂС‹ РІ СѓРіР»Сѓ С‚РѕР»СЊРєРѕ РѕС‚РІР»РµРєР°Р»Рё. РЎР°РјРё РєР»Р°РІРёС€Рё [ / ]
        # РїСЂРѕРґРѕР»Р¶Р°СЋС‚ РґРІРёРіР°С‚СЊ Р»Р°С‚РµРЅС‚РЅРѕСЃС‚СЊ, РїСЂРѕСЃС‚Рѕ РјРѕР»С‡Р°.

        # РљР»Р°РІРёС€Рё РёРіСЂС‹. Window РјРѕР¶РµС‚ РѕС‚СЃСѓС‚СЃС‚РІРѕРІР°С‚СЊ (headless/С‚РµСЃС‚С‹) -- С‚РѕРіРґР°
        # РїСЂРѕСЃС‚Рѕ РЅРµ РЅР° РєРѕРіРѕ РІРµС€Р°С‚СЊ РѕР±СЂР°Р±РѕС‚С‡РёРє, РёРіСЂР° РІСЃС‘ СЂР°РІРЅРѕ Р¶РёРІР°.
        if Window is not None:
            try:
                Window.bind(on_key_down=self._on_key)
            except Exception:                   # noqa: BLE001 -- РЅРµ СЂРѕРЅСЏРµРј
                pass


        # --- РІС‹Р±СЂР°С‚СЊ С‚СЂРµРє: РёР· РјРµРЅСЋ (track) Р»РёР±Рѕ РїРѕ РёРјРµРЅРё РєР°СЂС‚С‹ (CLI/С‚РµСЃС‚С‹) ---
        self.load_track(track if track is not None
                        else _track_for_map(self.map_name or None))

        Window.bind(size=self._on_game_window_resize)

    def _on_game_window_resize(self, _win, _size):
        """Подгонять верстку игры под окно при ресайзе / смене разрешения экрана."""
        self.size = Window.size
        self.pos = (0, 0)
        if self._finish_effect:
            self._finish_effect.size = Window.size
        if self.state == 'ended' and self._end_root is not None:
            self._clear_end()
            self._build_end_panel(finish_transform=False)

    def _is_android_mode(self):
        return (getattr(self, 'spawn_mode', 'auto') == 'android') or (
            getattr(self, 'spawn_mode', 'auto') == 'auto' and platform == 'android'
        )

    def _on_key(self, _win, key, *_a):
        """РљР»Р°РІРёС€Рё РёРіСЂС‹. РљРѕРіРґР° РѕС‚РєСЂС‹С‚Рѕ РјРµРЅСЋ, РёРіСЂР° РјРѕР»С‡РёС‚ (active=False).

        32 РџСЂРѕР±РµР» -- СЃС‚Р°СЂС‚/РїСЂРѕРґРѕР»Р¶РёС‚СЊ, 27 Esc -- РїР°СѓР·Р°, Р° РёР· РїР°СѓР·С‹/РіРѕС‚РѕРІРЅРѕСЃС‚Рё
        Esc СѓРІРѕРґРёС‚ РІ РјРµРЅСЋ, 122 Z / 120 X -- С‚Р°Рї, 91 [ / 93 ] -- СЃРёРЅС…СЂРѕРЅ.
        """
        if not self.active:
            return False
        if self.state in ('ready', 'paused') and key == 32:
            self._attempt_recorded = False
            self.start_track()
            return True
        if key == 27:
            if self.state == 'gameover':
                return True             # Esc не возвращает в игру при поражении
            if self.state in ('playing', 'paused'):
                self.toggle_pause()     # Esc: РїР°СѓР·Р° <-> РїСЂРѕРґРѕР»Р¶РµРЅРёРµ (+ РјРµРЅСЋ)
            elif self.on_menu is not None:
                self._stream_spawner.reset()
                self._stream_active = False
                self.on_menu()          # РёР· РіРѕС‚РѕРІРЅРѕСЃС‚Рё -- РЅР°Р·Р°Рґ РІ РјРµРЅСЋ
            return True
        if key == 91:
            self._audio_offset = max(0.0, self._audio_offset - 0.01)
            print('[SYNC] Р»Р°С‚РµРЅС‚РЅРѕСЃС‚СЊ Р·РІСѓРєР°: %+d РјСЃ'
                  % round(self._audio_offset * 1000))
        elif key == 93:
            self._audio_offset += 0.01
            print('[SYNC] Р»Р°С‚РµРЅС‚РЅРѕСЃС‚СЊ Р·РІСѓРєР°: %+d РјСЃ'
                  % round(self._audio_offset * 1000))
        elif key == 102 and self.state == 'playing' and not self.is_paused:
            # РєР»Р°РІРёС€Р° F -- РїРµСЂРµРјРѕС‚РєР° РЅР° 5 СЃРµРєСѓРЅРґ РґРѕ РєРѕРЅС†Р° С‚СЂРµРєР°.
            # РћСЃС‚Р°РІС€РёРµСЃСЏ ~5 СЃРµРєСѓРЅРґ РґРѕРёРіСЂС‹РІР°СЋС‚СЃСЏ С€С‚Р°С‚РЅРѕ, Р·Р°С‚РµРј СЃСЂР°Р±Р°С‚С‹РІР°РµС‚
            # РѕР±С‹С‡РЅС‹Р№ С„РёРЅРёС€ РёР· update() (С‡С‘СЂРЅР°СЏ РґС‹СЂР° -> СЌРєСЂР°РЅ СЃС‡С‘С‚Р°).
            duration = float(getattr(self, 'track_duration', 0.0) or 0.0)
            target_t = max(0.0, float(getattr(self, 'track_duration', 0.0)) - 5.0)
            if self._sound is not None and hasattr(self._sound, 'seek'):
                try:
                    self._sound.seek(target_t)
                except Exception:           # noqa: BLE001 -- seek РЅРµ РїРѕРґРґРµСЂР¶РёРІР°РµС‚СЃСЏ
                    pass
            # СЃРёРЅС…СЂРѕРЅРёР·РёСЂСѓРµРј РёРіСЂРѕРІС‹Рµ С‡Р°СЃС‹ СЃ РЅРѕРІРѕР№ РїРѕР·РёС†РёРµР№ Р°СѓРґРёРѕ, РёРЅР°С‡Рµ
            # now РїРѕР±РµР¶РёС‚ РѕС‚ СЃС‚Р°СЂРѕР№ С‚РѕС‡РєРё Рё РЅР°РєРѕРїР»РµРЅРЅС‹Рµ РЅРѕС‚С‹ РІС‹РїР»СЋРЅСѓС‚СЃСЏ
            # РїР°С‡РєРѕР№ РІРјРµСЃС‚Рѕ СЂР°РІРЅРѕРјРµСЂРЅРѕРіРѕ СЃРїР°РІРЅР° Р·Р° РїРѕСЃР»РµРґРЅРёРµ 5 СЃРµРєСѓРЅРґ
            self._paused_pos = target_t
            self.start_timestamp = time.perf_counter()
            self._cur_now = target_t
            # РїРѕРґРЅРёРјР°РµРј note_pointer Р·Р° СѓР¶Рµ РїСЂРѕС€РµРґС€РёРµ СЃРѕР±С‹С‚РёСЏ, С‡С‚РѕР±С‹ РѕРЅРё
            # РЅРµ СЃРїР°РІРЅРёР»РёСЃСЊ РїР°С‡РєРѕР№ РїРѕСЃР»Рµ РїРµСЂРµРјРѕС‚РєРё
            target_tick = target_t / self.tick_duration
            while (self.note_pointer < len(self.level_notes)
                   and (self.level_notes[self.note_pointer]['tick']
                        - self.ahead_ticks) <= target_tick):
                self.note_pointer += 1
            self._idx = self.note_pointer
            return True
        elif key == 103 and self.state == 'playing' and not self.is_paused:
            # РєР»Р°РІРёС€Р° G -- РїРµСЂРµРјРѕС‚РєР° РЅР° 30 СЃРµРєСѓРЅРґ РґРѕ РєРѕРЅС†Р° С‚СЂРµРєР°.
            duration = float(getattr(self, 'track_duration', 0.0) or 0.0)
            win = self._stream_spawner._get_window(self.map_name, self.track_title, None)
            if win is not None:
                target_t = max(0.0, float(win[0]) - 3.0)
                if duration > 0.0:
                    target_t = min(target_t, max(0.0, duration - 1.0))
            else:
                if duration > 0.0:
                    target_t = min(30.0, max(0.0, duration - 1.0))
                else:
                    target_t = 30.0
            if self._sound is not None and hasattr(self._sound, 'seek'):
                try:
                    self._sound.seek(target_t)
                except Exception:           # noqa: BLE001 -- seek РЅРµ РїРѕРґРґРµСЂР¶РёРІР°РµС‚СЃСЏ
                    pass
            # Очистка активных сфер на экране, чтобы при прыжке на 0:30 не оставались старые шары
            for n in list(self._active):
                self._remove(n)
            self._active = []
            self._stream_spawner.reset()
            self._stream_active = False
            # РїРѕРґРЅРёРјР°РµРј note_pointer Р·Р° СѓР¶Рµ РїСЂРѕС€РµРґС€РёРµ СЃРѕР±С‹С‚РёСЏ, С‡С‚РѕР±С‹ РѕРЅРё
            # РЅРµ СЃРїР°РІРЅРёР»РёСЃСЊ РїР°С‡РєРѕР№ РїРѕСЃР»Рµ РїРµСЂРµРјРѕС‚РєРё
            if target_t < (self._cur_now or 0.0):
                self.note_pointer = 0
            self._paused_pos = target_t
            self.start_timestamp = time.perf_counter()
            self._cur_now = target_t
            target_tick = target_t / self.tick_duration
            while (self.note_pointer < len(self.level_notes)
                   and (self.level_notes[self.note_pointer]['tick']
                        - self.ahead_ticks) <= target_tick):
                self.note_pointer += 1
            self._idx = self.note_pointer
            return True
        elif self.state in ('playing', 'effects') and key in (122, 120):
            try:
                wx, wy = Window.mouse_pos
                self._try_tap(float(wx), float(wy))
            except Exception:                   # noqa: BLE001 -- РѕРєРЅРѕ Р±РµР· РјС‹С€Рё
                pass
        return False

    # --- РґРёРЅР°РјРёС‡РµСЃРєРёР№ СЂР°Р·РіРѕРЅ: С„Р°Р·С‹ Рё РїР»РѕС‚РЅРѕСЃС‚СЊ РїРѕ РїСЂРѕРіСЂРµСЃСЃСѓ -------------------
    def _progress(self, t):
        """РџСЂРѕРіСЂРµСЃСЃ С‚СЂРµРєР° 0..1 РїРѕ РІСЂРµРјРµРЅРё t (РґР»РёС‚РµР»СЊРЅРѕСЃС‚СЊ РёР· РєР°СЂС‚С‹)."""
        dur = float(self.map_data.get('duration') or 0.0)
        if dur <= 0.0:
            return 0.0
        return max(0.0, min(1.0, float(t) / dur))

    def _phase_weights(self, p):
        """Р’РµСЃР° РЅР°РїСЂР°РІР»РµРЅРёР№ РїРѕРґР°С‡Рё: СЃРЅРёР·Сѓ РІСЃРµРіРґР°, Р±РѕРєРѕРІС‹Рµ Рё РІРµСЂС… -- СЂР°Р·РіРѕРЅ."""
        span_side = max(1e-6, PHASE_SIDE_FULL - PHASE_SIDE_IN)
        span_top = max(1e-6, PHASE_TOP_FULL - PHASE_TOP_IN)
        return (1.0,
                _sstep((p - PHASE_SIDE_IN) / span_side),
                _sstep((p - PHASE_TOP_IN) / span_top))

    def _density(self, p):
        """Р”РѕР»СЏ СЃРїР°РІРЅРёРјС‹С… РЅРѕС‚: РѕС‚ DENSITY_START РІ РЅР°С‡Р°Р»Рµ РґРѕ 1.0 -- СЂР°Р·РіРѕРЅ."""
        d = _sstep(p / max(1e-6, DENSITY_FULL_AT))
        return DENSITY_START + (1.0 - DENSITY_START) * d

    def _pick_mode(self, t, dur):
        """РќР°РїСЂР°РІР»РµРЅРёРµ РїРѕРґР°С‡Рё: side/top/bottom по времени t и длительности dur."""
        p = float(t) / dur if dur > 0.0 else 0.0
        if p < 0.15:
            p_side = 0.0
        else:
            dt_side = max(0.0, float(t) - 0.15 * float(dur))
            p_side = min(0.33, 0.10 + int(dt_side // 2.0) * 0.01)
        if p < 0.35:
            p_top = 0.0
        else:
            dt_top = max(0.0, float(t) - 0.35 * float(dur))
            p_top = min(0.33, 0.10 + int(dt_top // 2.0) * 0.01)
        r = random.random()
        if r < p_side:
            return 'side'
        if r < p_side + p_top:
            return 'top'
        return 'bottom'

    # --- СЃРїР°РІРЅ РЅРѕС‚ РёР· JSON ----------------------------------------------------
    def _spawn_due(self, now):
        """Р’С‹С‡РёСЃР»СЏРµС‚ РІСЂРµРјСЏ СѓРїСЂРµР¶РґРµРЅРёСЏ СЃРїР°РІРЅР° (С…СЂР°РЅРёС‚ РІ self.ahead_*).

        РЎС‚Р°СЂС‹Р№ С†РёРєР» СЃРїР°РІРЅР° РїРµСЂРµРЅРµСЃРµРЅ РІ update() вЂ” С‚РёРє-Р±Р°Р·РёСЃРЅС‹Р№ while.
        """
        h = self.fx._view_h()
        scale = max(0.5, float(h) / 600.0)
        toss_g = 1500.0 * scale
        toss_g_down = 375.0 * scale
        launch_y_bot = -90.0 * scale
        top_margin = 110.0 * scale
        peak_jitter = 45.0 * scale
        peak = h * TOSS_PEAK + peak_jitter        # СЃР°РјС‹Р№ РІС‹СЃРѕРєРёР№ Р°РїРµРєСЃ
        drop_b = max(1.0, peak - launch_y_bot)        # СЃРЅРёР·Сѓ РґРѕ Р°РїРµРєСЃР°
        drop_t = max(1.0, (h + top_margin)      # СЃРІРµСЂС…Сѓ РґРѕ Р°РїРµРєСЃР°
                     - (h * TOSS_PEAK - peak_jitter))
        # 'top' Р»РµС‚РёС‚ СЃРІРµСЂС…Сѓ РІРґРІРѕРµ РјРµРґР»РµРЅРЅРµРµ (TOP_G_K) => СЂРѕР¶РґР°РµС‚СЃСЏ РІРґРІРѕРµ СЂР°РЅСЊС€Рµ
        ahead = max(math.sqrt(2.0 * drop_b / toss_g),
                    math.sqrt(2.0 * drop_t / (toss_g * TOP_G_K))) + 0.05
        self.ahead_seconds = ahead
        self.ahead_ticks = ahead / self.tick_duration

    def _remove(self, s):
        """РЈР±СЂР°С‚СЊ СЃС„РµСЂСѓ Рё РёР· СЃРїРёСЃРєР°, Рё РёР· РґРµСЂРµРІР° РІРёРґР¶РµС‚РѕРІ (РѕСЃС‚РѕСЂРѕР¶РЅРѕ)."""
        if s in self._active:
            self._active.remove(s)
        try:
            if s.parent is not None:
                s.parent.remove_widget(s)
        except Exception:                       # noqa: BLE001
            pass

    def _pick_series_color_dota(self, pool):
        """Р’Р·РІРµС€РµРЅРЅС‹Р№ РїСЃРµРІРґРѕ-РІС‹Р±РѕСЂ С†РІРµС‚Р° РёР· РїСѓР»Р° (Р»РѕРіРёРєР° Dota 2).

        РџСЂР°РІРёР»Р°:
          * РќР•РџРћР’РўРћР РЇР•РњРћРЎРўР¬: С‚РµРєСѓС‰РёР№ self.current_series_color РёСЃРєР»СЋС‡Р°РµС‚СЃСЏ
            РёР· РєР°РЅРґРёРґР°С‚РѕРІ -- РѕРґРёРЅ Рё С‚РѕС‚ Р¶Рµ С†РІРµС‚ РІ РґРІСѓС… СЃРµСЂРёСЏС… РїРѕРґСЂСЏРґ
            РЅРµРІРѕР·РјРѕР¶РµРЅ РЅРё РІ РѕР±С‹С‡РЅРѕРј СЂРµР¶РёРјРµ, РЅРё РІ Р РµР¶РёРјРµ Р‘РµР·СѓРјРёСЏ (Р»РёРјРёС‚ 1).
          * РџР РРћР РРўР•Рў Р”РђР’РќРћ РќР• Р‘Р«Р’РЁРРҐ: РІРµСЃ С†РІРµС‚Р° = СЂР°Р·СЂС‹РІ
            (color_pick_no - last_seen), С‚.Рµ. СЃРєРѕР»СЊРєРѕ РІС‹Р±РѕСЂРѕРІ РѕРЅ РЅРµ Р·РІСѓС‡Р°Р».
            РЎСЂРµРґРё РєР°РЅРґРёРґР°С‚РѕРІ Р±РµСЂСѓС‚СЃСЏ С‚РѕР»СЊРєРѕ С†РІРµС‚Р° СЃ РњРђРљРЎРРњРђР›Р¬РќР«Рњ СЂР°Р·СЂС‹РІРѕРј;
            СЃСЂРµРґРё СЂР°РІРЅС‹С… -- С‡РёСЃС‚С‹Р№ random, С‡С‚РѕР±С‹ Р¶РёР·РЅСЊ РЅРµ Р±С‹Р»Р° РґРµС‚РµСЂРјРёРЅРёСЂРѕРІР°РЅРЅРѕР№.
        """
        now = self.color_pick_no
        cur = self.current_series_color
        # last_seen = РЅРѕРјРµСЂ РІС‹Р±РѕСЂР°, РєРѕРіРґР° С†РІРµС‚ Р·РІСѓС‡Р°Р»; РЅРёРєРѕРіРґР° РЅРµ РёРіСЂР°Р» -> -1
        best_gap = -1
        best = []
        for c in pool:
            c = tuple(c)
            if c == cur:
                continue                       # РќР•РџРћР’РўРћР РЇР•РњРћРЎРўР¬ РїРѕРґСЂСЏРґ
            gap = now - self.color_last_seen.get(c, -1)
            if gap > best_gap:
                best_gap = gap
                best = [c]
            elif gap == best_gap:
                best.append(c)
        if not best:                           # РґРµРіСЂР°РґР°С†РёСЏ: РїСѓР» РёР· 1 С†РІРµС‚Р°
            return cur
        pick = random.choice(best)
        self.color_last_seen[pick] = now       # Р·Р°РїРѕРјРЅРёР»Рё, РєРѕРіРґР° РѕРЅ Р·РІСѓС‡Р°Р»
        return pick

    def _next_series_color(self, figure=None):
        """РЎРјРµРЅР° СЃРµСЂРёР№: 10 -> 9 -> 8 -> ... -> 1 (Р РµР¶РёРј Р‘РµР·СѓРјРёСЏ).

        РљР°Рє С‚РѕР»СЊРєРѕ Р»РёРјРёС‚ РґРѕС…РѕРґРёС‚ РґРѕ 1, РѕРЅ РѕСЃС‚Р°С‘С‚СЃСЏ СЂР°РІРЅС‹Рј 1 Р”Рћ РљРћРќР¦Рђ РўР Р•РљРђ,
        Рё РєР°Р¶РґР°СЏ СЃР»РµРґСѓСЋС‰Р°СЏ С„РёРіСѓСЂР° РІС‹Р±РёСЂР°РµС‚ РЅРѕРІС‹Р№ С†РІРµС‚. РЎР°Рј С†РІРµС‚ РІС‹Р±РёСЂР°РµС‚
        _pick_series_color_dota(): Р±РµР· РїРѕРІС‚РѕСЂРѕРІ РїРѕРґСЂСЏРґ + РїСЂРёРѕСЂРёС‚РµС‚ С‚РµРј,
        РєС‚Рѕ РґР°РІРЅРѕ РЅРµ РїРѕСЏРІР»СЏР»СЃСЏ РЅР° СЌРєСЂР°РЅРµ.
        """
        pool = list(FIGURES.get(figure, FIGURES['star']))

        # СЃР°РјС‹Р№ РїРµСЂРІС‹Р№ Р·Р°РїСѓСЃРє С‚СЂРµРєР° -- РїРѕР»РЅС‹Р№ СЃР±СЂРѕСЃ РёСЃС‚РѕСЂРёРё
        if self.current_series_color is None:
            self.color_series_limit = 10
            self.color_series_counter = 0
            self.color_last_seen = {}
            self.color_pick_no = 1
            self.current_series_color = self._pick_series_color_dota(pool)
            self.color_series_counter = 1
            return self.current_series_color

        # С‚РµРєСѓС‰Р°СЏ СЃРµСЂРёСЏ РїРѕР»РЅРѕСЃС‚СЊСЋ РѕС‚СЂР°Р±РѕС‚Р°Р»Р° -> СЃРїСѓСЃРє Р»РёРјРёС‚Р° + РЅРѕРІС‹Р№ С†РІРµС‚
        if self.color_series_counter >= self.color_series_limit:
            self.color_series_counter = 0

            # РЈРјРµРЅСЊС€Р°РµРј Р»РёРјРёС‚, РЅРѕ РµСЃР»Рё РґРѕС€Р»Рё РґРѕ 1 -- Р¶РµСЃС‚РєРѕ РґРµСЂР¶РёРј 1 РґРѕ РєРѕРЅС†Р° С‚СЂРµРєР°!
            if self.color_series_limit > 1:
                self.color_series_limit -= 1

            self.color_pick_no += 1
            self.current_series_color = self._pick_series_color_dota(pool)

        self.color_series_counter += 1
        return self.current_series_color

    def _distinct_color(self, rgb, figure):
        """РџСЂРё РќР•РЎРљРћР›Р¬РљРРҐ Р°РєС‚РёРІРЅС‹С… СЌС„С„РµРєС‚Р°С…: Сѓ РѕР±СЉРµРєС‚РѕРІ Р РђР—РќР«РҐ С‚РёРїРѕРІ,
        Р»РµС‚СЏС‰РёС… РЅР° СЌРєСЂР°РЅРµ РѕРґРЅРѕРІСЂРµРјРµРЅРЅРѕ, РЅРµ РјРѕР¶РµС‚ Р±С‹С‚СЊ РѕРґРёРЅР°РєРѕРІРѕРіРѕ С†РІРµС‚Р°.

        Р•СЃР»Рё С†РІРµС‚ РЅРѕРІРѕР№ С„РёРіСѓСЂС‹ СѓР¶Рµ Р·Р°РЅСЏС‚ Р°РєС‚РёРІРЅРѕР№ С„РёРіСѓСЂРѕР№ РґСЂСѓРіРѕРіРѕ С‚РёРїР° --
        Р·Р°РјРµРЅСЏРµРј РµРіРѕ РЅР° РґСЂСѓРіРѕР№ РѕС‚С‚РµРЅРѕРє РёР· РїСѓР»Р° СЌС‚РѕР№ С„РёРіСѓСЂС‹ (РІ РїРµСЂРІСѓСЋ РѕС‡РµСЂРµРґСЊ
        РЅРµ Р·Р°РЅСЏС‚С‹Р№ РќРРљРђРљРРњ Р°РєС‚РёРІРЅС‹Рј РѕР±СЉРµРєС‚РѕРј). РЎРѕСЃС‚РѕСЏРЅРёРµ СЃРµСЂРёР№
        (current_series_color/limit/counter) РЅРµ С‚СЂРѕРіР°РµРј -- СЌС‚Рѕ С‡РёСЃС‚Рѕ
        РІРёР·СѓР°Р»СЊРЅРѕРµ СЂР°Р·РІРµРґРµРЅРёРµ, СЃР°РјРё СЃРµСЂРёРё РїСЂРѕРґРѕР»Р¶Р°СЋС‚ РёРґС‚Рё РїРѕ СЂР°СЃРїРёСЃР°РЅРёСЋ.
        РћРґРёРЅ Р°РєС‚РёРІРЅС‹Р№ СЌС„С„РµРєС‚ -- РїСЂРѕРІРµСЂРєР° РЅРµ РЅСѓР¶РЅР° (РІСЃРµ РѕР±СЉРµРєС‚С‹ РѕРґРЅРѕРіРѕ С‚РёРїР°).
        """
        rgb = tuple(rgb)
        if len(self.active_shapes) < 2:
            return rgb                 # РѕРґРёРЅ СЌС„С„РµРєС‚ -- СЃРµСЂРёРё РЅРµ С‚СЂРѕРіР°РµРј
        taken_other = {tuple(s.rgb) for s in self._active
                       if getattr(s, 'rgb', None) is not None
                       and s.figure != figure}
        if rgb not in taken_other:
            return rgb                 # РєРѕРЅС„Р»РёРєС‚Р° РЅРµС‚ -- С†РІРµС‚ СЃРµСЂРёРё РѕСЃС‚Р°С‘С‚СЃСЏ
        pool = [tuple(c) for c in FIGURES.get(figure, FIGURES['star'])]
        taken_all = {tuple(s.rgb) for s in self._active
                     if getattr(s, 'rgb', None) is not None}
        free = ([c for c in pool if c not in taken_all]
                or [c for c in pool if c not in taken_other and c != rgb]
                or [c for c in pool if c != rgb])
        return random.choice(free)

    def _spawn_one_legacy(self, n):
        """РЎРѕР·РґР°С‚СЊ РѕРґРЅСѓ СЃС„РµСЂСѓ РїРѕ РЅРѕС‚Рµ РєР°СЂС‚С‹ (СЃ РІС‹С‚РµСЃРЅРµРЅРёРµРј РїСЂРё РїРµСЂРµРїРѕР»РЅРµРЅРёРё)."""
        while len(self._active) >= MAX_NOTES:
            # РІС‹С‚РµСЃРЅСЏРµРј Р¶РёРІСѓСЋ СЃС„РµСЂСѓ, РЅРѕ РЅРµ РіР°СЃРЅСѓС‰СѓСЋ -- РµС‘ СЂР°СЃС‚РІРѕСЂРµРЅРёРµ РєРѕСЂРѕС‡Рµ
            victim = next((c for c in self._active if c.died_at is None),
                          self._active[0])
            self._remove(victim)
        w = self.fx._view_w()
        h = self.fx._view_h()
        # РЅР°РїСЂР°РІР»РµРЅРёРµ РїРѕРґР°С‡Рё РїРѕ РїСЂРѕРіСЂРµСЃСЃСѓ С‚СЂРµРєР° (РґРёРЅР°РјРёС‡РµСЃРєРёР№ СЂР°Р·РіРѕРЅ)
        now = float(n['t'])
        # --- Нейтронная звезда: 5% шанс на ноту, не раньше 8.0 с, не чаще раза в 3.5 с ---
        is_neutron = bool(now >= 8.0
                          and random.random() < 0.08
                          and now - self._neutron_last_spawn >= 3.5)
        nx = ny = 0.0
        neutron_speed = 0.0
        if is_neutron:
            self._neutron_last_spawn = now
        mode = self._pick_mode(n['t'], float(self.map_data.get('duration') or 0.0))
        scale = max(0.5, float(h) / 600.0)
        toss_g = 1500.0 * scale
        toss_g_down = 375.0 * scale
        launch_y_bot = -90.0 * scale
        top_margin = 110.0 * scale
        peak_jitter = 45.0 * scale
        x_min = 90.0 * scale
        v0_top = 288.0 * scale
        ay = h * TOSS_PEAK + random.uniform(-peak_jitter, peak_jitter)
        # РіСЂР°РІРёС‚Р°С†РёСЏ РїРѕР»С‘С‚Р°: Сѓ СЂРµР¶РёРјР° 'top' РѕРЅР° РјСЏРіС‡Рµ (Р»РµР№С‚-РіРµР№Рј, РІРґРІРѕРµ
        # РјРµРґР»РµРЅРЅРµРµ СЃРІРµСЂС…Сѓ РІРЅРёР·) -- Р·Р°РґР°С‘С‚СЃСЏ РЅРёР¶Рµ РІ РІРµС‚РєРµ
        g_up, g_down = toss_g, toss_g_down
        if mode == 'side':
            # РґСѓРіР° СЃ Р‘РћРљРћР’РћР“Рћ РЅРёР¶РЅРµРіРѕ СѓРіР»Р° С‡РµСЂРµР· С†РµРЅС‚СЂ РЅР° РґСЂСѓРіРѕР№ РєСЂР°Р№
            side = random.choice((-1.0, 1.0))
            ax = w * 0.5 + random.uniform(-60.0, 60.0)
            launch_y = launch_y_bot
            g_up = toss_g * TOP_G_K
            g_down = toss_g_down * TOP_G_K
            rise = math.sqrt(max(0.05, 2.0 * (ay - launch_y) / g_up))
            # РіРѕСЂРёР·РѕРЅС‚Р°Р»СЊРЅР°СЏ СЃРєРѕСЂРѕСЃС‚СЊ -15% (SIDE_SPEED_K): РґСѓРіР° РёРґС‘С‚ РјРµРґР»РµРЅРЅРµРµ,
            # РЅРѕ Р°РїРµРєСЃ РїРѕ-РїСЂРµР¶РЅРµРјСѓ Р РћР’РќРћ РІ Р±РёС‚ -- СЂРёС‚Рј РЅРµ РјРµРЅСЏРµС‚СЃСЏ
            vx = side * (w * TOSS_TRAVEL * SIDE_SPEED_K) / (2.0 * rise)
        elif mode == 'top':
            # РїР°РґРµРЅРёРµ РЎР’Р•Р РҐРЈ: СЃС‚Р°СЂС‚ РЅР°Рґ СЌРєСЂР°РЅРѕРј, РЅРёР· РґСѓРіРё -- СЂРѕРІРЅРѕ РІ Р±РёС‚.
            ax = random.uniform(w * 0.2, w * 0.8)
            launch_y = h + top_margin
            v0 = v0_top
            dist_y = max(1.0, launch_y - ay)
            g_up = (v0 * v0) / (2.0 * dist_y)
            g_down = g_up * 0.25
            rise = v0 / g_up
            vx = random.uniform(-40.0, 40.0)     # РїРѕС‡С‚Рё РІРµСЂС‚РёРєР°Р»СЊРЅС‹Р№ СЃРїСѓСЃРє
        else:  # 'bottom' -- РІРµСЂС‚РёРєР°Р»СЊРЅС‹Р№ РїРѕРґР±СЂРѕСЃ РЎРќРР—РЈ, Р°РїРµРєСЃ РІ Р±РёС‚
            ax = random.uniform(x_min, w - x_min)
            launch_y = launch_y_bot
            rise = math.sqrt(max(0.05, 2.0 * (ay - launch_y) / toss_g))
            vx = random.uniform(-40.0, 40.0)
        if is_neutron:
            # Нейтронная звезда: прямой равномерный полёт без дуги, скорость
            # в 2 раза ниже обычной боковой звезды (~w * 0.225 пикселей/с).
            speed = w * 0.225
            nx, ny = random.choice(NEUTRON_DIRS)
            neutron_speed = speed
            # Рождаемся за противоположным краем экрана (с джиттером) и
            # проносимся через него насквозь.
            if nx > 0.0:
                ax = random.uniform(-0.15 * w, 0.0)
            elif nx < 0.0:
                ax = random.uniform(w, 1.15 * w)
            else:
                ax = random.uniform(0.0, w)
            if ny > 0.0:
                ay = random.uniform(-0.15 * h, 0.0)
            elif ny < 0.0:
                ay = random.uniform(h, 1.15 * h)
            else:
                ay = random.uniform(0.0, h)
            vx = 0.0
            rise = 0.8
            launch_y = TOSS_LAUNCH_Y
            g_up = TOSS_G
            g_down = TOSS_G_DOWN
            mode = 'side'
        # РєР°Р¶РґР°СЏ С‡РµС‚РІС‘СЂС‚Р°СЏ Р·РІРµР·РґР° -- РґРѕРї. РїР°Р»РёС‚СЂР° Genesis: Р±РµР»Р°СЏ/РіРѕР»СѓР±Р°СЏ/С„РёРѕР».
        star_type = 1.0
        # С„РёРіСѓСЂР°: РєСѓР± РєР°Р¶РґР°СЏ CUBE_EVERY-СЏ, РІРѕРґР° РєР°Р¶РґР°СЏ WATER_EVERY-СЏ
        # (СЃРј. pick_figure); РІ РїСЂРµРІСЊСЋ РјРѕР¶РЅРѕ С„РѕСЂСЃРёСЂРѕРІР°С‚СЊ
        figure = pick_figure(self._idx, self._force_figure,
                             self.active_shapes)
        if is_neutron:
            figure = 'star'
        # С†РІРµС‚ Р”РРЎРљР Р•РўРќРћ РїРѕ РІСЂРµРјРµРЅРё: СЃС‚Р°РґРёРё РїР°Р»РёС‚СЂС‹ РёРґСѓС‚ РїРѕ СЂР°СЃРїРёСЃР°РЅРёСЋ
        # COLOR_SCHEDULE (10/7/7/5/5 c), РїРµСЂРµРєР»СЋС‡РµРЅРёРµ Р Р«Р’РљРћРњ, Р±РµР· Р±Р»РµРЅРґРёРЅРіР°,
        # РїРѕСЃР»Рµ 34 c -- СЃР»СѓС‡Р°Р№РЅС‹Р№ С†РІРµС‚ РёР· РїСѓР»Р° С„РёРіСѓСЂС‹. Р’ РїСЂРµРІСЊСЋ <Р­С„С„РµРєС‚С‹>
        # РјСѓР·С‹РєРё РЅРµС‚ -- СЃС‡РёС‚Р°РµРј РѕС‚ РµРіРѕ СЃРѕР±СЃС‚РІРµРЅРЅС‹С… С‡Р°СЃРѕРІ, РёРЅР°С‡Рµ -- РѕС‚ РІСЂРµРјРµРЅРё
        # РЅРѕС‚С‹ РІ С‚СЂРµРєРµ.
        t_col = self._fx_clock if self.state == 'effects' else n['t']
        # С†РІРµС‚ СЃРµСЂРёРё; РїСЂРё РќР•РЎРљРћР›Р¬РљРРҐ Р°РєС‚РёРІРЅС‹С… СЌС„С„РµРєС‚Р°С… _distinct_color
        # СЂР°Р·РІРѕРґРёС‚ С†РІРµС‚Р° СЂР°Р·РЅС‹С… С‚РёРїРѕРІ, С‡С‚РѕР±С‹ РЅРµ СЃРѕРІРїР°РґР°Р»Рё РЅР° СЌРєСЂР°РЅРµ СЃСЂР°Р·Сѓ
        if figure == 'star' and not is_neutron:
            rgb = figure_rgb('star', 0.0)
        else:
            rgb = self._distinct_color(self._next_series_color(figure), figure)
        if is_neutron:
            rgb = NEUTRON_RGB
        is_red_dwarf = False
        if not is_neutron and figure == 'star' and n['t'] >= 5.0:
            chance = min(0.30, 0.10 + int((n['t'] - 5.0) // 2.0) * 0.01)
            if random.random() < chance:
                is_red_dwarf = True
                rgb = (1.0, 0.16, 0.16)
        _scale_mult = getattr(self, 'user_scale_mult', 1.0)
        if is_red_dwarf:
            _scale_mult *= 0.70
        s = FlySphere(ax, ay, vx, rise, n['t'], n.get('kind', 'onset'),
                      star_type=star_type, screen_w=w, screen_h=h,
                      mode=mode, launch_y=launch_y, figure=figure,
                      g_up=g_up, g_down=g_down,
                      rgb=rgb, scale_mult=_scale_mult,
                      is_neutron=is_neutron, neutron_dir=(nx, ny),
                      neutron_speed=neutron_speed,
                      is_red_dwarf=is_red_dwarf)
        self._active.append(s)
        self.add_widget(s)

    def _spawn_one(self, n):
        """Спавн сфер: FlowDirector на Android, legacy — на ПК."""
        use_android_flow = (self.spawn_mode == 'android') or (
            self.spawn_mode == 'auto' and platform == 'android'
        )
        if not use_android_flow or self.state == 'effects':
            return self._spawn_one_legacy(n)

        w = self.fx._view_w()
        h = self.fx._view_h()
        t = n['t']

        # Фильтр частоты нот: плавный старт без спама шаров
        if getattr(self, 'level_timeline', None):
            min_gap = 0.22
        elif t < 10.0:
            min_gap = 0.85
        elif t < 22.0:
            min_gap = 0.42
        else:
            min_gap = 0.20
        if self._last_note_t is not None and (t - self._last_note_t) < min_gap:
            return
        self._last_note_t = t

        if not getattr(self, '_timeline_checked', False):
            self._timeline_checked = True
            tl = getattr(self, 'level_timeline', None) or (self.map_data.get('timeline') if isinstance(getattr(self, 'map_data', None), dict) else None)
            if tl is None:
                for cand_name in (getattr(self, 'map_name', ''), getattr(getattr(self, 'track', None), 'map_name', '')):
                    if not cand_name:
                        continue
                    for cand in (
                        os.path.join(MAPS_DIR, cand_name + '.json'),
                        os.path.join(MAPS_DIR, cand_name.replace('-', '_') + '.json'),
                        os.path.join(MAPS_DIR, cand_name.replace('_', '-') + '.json'),
                    ):
                        if os.path.exists(cand):
                            try:
                                with open(cand, encoding='utf-8') as f:
                                    tl = json.load(f).get('timeline')
                            except Exception:
                                tl = None
                            if tl is not None:
                                break
                    if tl is not None:
                        break
            if tl is not None:
                self.level_timeline = tl
                self._flow_dir = FlowDirector(timeline=tl)
                print('[Timeline] Loaded %d rules' % len(tl))

        # Живые потоки (FlowDirector): вертикальные колонки
        specs = self._flow_dir.spawn_specs(t, w, h, kind=n.get('kind', 'onset'))
        for sp in specs:
            while len(self._active) >= MAX_NOTES:
                victim = next((c for c in self._active if c.died_at is None),
                              self._active[0])
                self._remove(victim)
            figure = pick_figure(self._idx, self._force_figure, self.active_shapes)
            rgb = self._distinct_color(self._next_series_color(figure), figure)
            s = FlySphere(
                ax=sp['tx'], ay=sp['ty'], vx=0.0, rise=sp['rise'],
                hit_time=t,
                kind=n.get('kind', 'onset'), screen_w=w, screen_h=h,
                figure=figure, rgb=rgb, path_fn=sp['path_fn'],
                depth_scale=sp['depth_scale'], max_life=sp['max_life'],
                scale_mult=getattr(self, 'user_scale_mult', 1.0),
            )
            self._active.append(s)
            self.add_widget(s)

    def _spawn_stream_sphere(self, path_fn, hit_time, rise, max_life, rgb):
        """Создаёт белую звезду-потокок по готовой траектории Bezier."""
        s = FlySphere(0.0, 0.0, 0.0, rise, hit_time, 'onset',
                      screen_w=self.width, screen_h=self.height,
                      figure='star', rgb=rgb,
                      path_fn=path_fn, max_life=max_life,
                      scale_mult=0.86)
        self._active.append(s)
        self.add_widget(s)

    # --- СЂР°Р·СЂРµР·С‹: РўРђРџ РїРѕ СЃС„РµСЂРµ РёР»Рё РЎР’РђР™Рџ РјС‹С€РєРѕР№ С‡РµСЂРµР· РЅРµС‘ ---------------------
    def _try_tap(self, cx, cy):
        """РўР°Рї РїРѕ СЃС„РµСЂРµ = СЂР°Р·СЂРµР· (РґР»СЏ С‚РµС…, РєС‚Рѕ РЅРµ СЃРІР°Р№РїР°РµС‚).

        Р‘РµСЂС‘Рј Р±Р»РёР¶Р°Р№С€СѓСЋ СЃС„РµСЂСѓ РІ СЂР°РґРёСѓСЃРµ РµС‘ Р¶Рµ С…РёС‚Р±РѕРєСЃР°: РїРѕРїР°РґР°РЅРёРµ С‡РµСЃС‚РЅРѕРµ,
        СЂРѕРІРЅРѕ РїРѕ РІРёРґРёРјРѕРјСѓ РґРёСЃРєСѓ.
        """
        now = self.audio_now()
        best = None
        best_d = 1e9
        for s in list(self._active):
            if not s.sliceable(now):
                continue
            d = math.hypot(s.x - cx, s.y - cy)
            if d <= s.radius_at(now) and d < best_d:
                best = s
                best_d = d
        if best is None:
            return
        print('[HIT] С‚Р°Рї: РґРѕ С†РµРЅС‚СЂР° %.1f px (РґРёСЃРє %.1f,%.1f) @ %+.0f РјСЃ'
              % (best_d, best.x, best.y, (now - best.hit_time) * 1000.0))
        self._slice(best, now)

    def _hb_samples(self, s, t0, t1):
        """Р¦РµРїРѕС‡РєР° С…РёС‚Р±РѕРєСЃРѕРІ РІРґРѕР»СЊ РїСѓС‚Рё СЃС„РµСЂС‹ Р·Р° РёРЅС‚РµСЂРІР°Р» [t0, t1]."""
        t0 = max(float(t0), s._born)         # РґРѕ СЂРѕР¶РґРµРЅРёСЏ СЃСЌРјРїР»РѕРІ РЅРµС‚
        if t1 < t0:
            t0 = t1                          # РЅРµСЃС‚СЂРµР»Р°РµРјРѕРµ РІСЂРµРјСЏ -> РѕРґРЅР° С‚РѕС‡РєР°
        k = self._cut_k()                    # INCREDIBLE: СЂР°РґРёСѓСЃ СЃСЂРµР·Р° x1
        x0, y0 = s.pos_at(t0)
        x1, y1 = s.pos_at(t1)
        yield x0, y0, s.radius_at(t0) * k, t0
        if t1 <= t0:
            return
        # РРґС‘Рј РїРѕ РџРЈРўР, Р° РЅРµ РїРѕ РІСЂРµРјРµРЅРё: СЃРєРѕСЂРѕСЃС‚СЊ РЅР° РґСѓРіРµ РјРµРЅСЏРµС‚СЃСЏ
        # (РїР°СЂР°Р±РѕР»Р°), СЂР°РІРЅС‹Рµ С€Р°РіРё РІСЂРµРјРµРЅРё РґР°Р»Рё Р±С‹ РЅРµСЂРµРіСѓР»СЏСЂРЅС‹Р№ С€Р°Рі РІ px.
        # РђРїРїСЂРѕРєСЃРёРјРёСЂСѓРµРј РєСЂРёРІСѓСЋ Р»РѕРјР°РЅРѕР№ РёР· 64 Р·РІРµРЅСЊРµРІ, РєРѕРїРёРј РґРёСЃС‚Р°РЅС†РёСЋ Рё
        # РІС‹РґР°С‘Рј СЃСЌРјРїР» СЂРѕРІРЅРѕ С‚Р°Рј, РіРґРµ РЅР°РєРѕРїР»РµРЅРѕ HB_STEP px; РІСЂРµРјСЏ РІ С‚РѕС‡РєРµ
        # РїРµСЂРµСЃРµС‡РµРЅРёСЏ РёРЅС‚РµСЂРїРѕР»РёСЂСѓРµС‚СЃСЏ Р»РёРЅРµР№РЅРѕ. Р“Р°СЂР°РЅС‚РёСЏ: СЂР°СЃСЃС‚РѕСЏРЅРёРµ РјРµР¶РґСѓ
        # СЃРѕСЃРµРґРЅРёРјРё СЃСЌРјРїР»Р°РјРё <= HB_STEP.
        nsub = 64
        acc = 0.0
        lx, ly, lt = x0, y0, t0
        for i in range(1, nsub + 1):
            t = t0 + (t1 - t0) * i / nsub
            x, y = s.pos_at(t)
            seg = math.hypot(x - lx, y - ly)
            if seg <= 0.0:
                continue
            while acc + seg >= HB_STEP:
                need = HB_STEP - acc
                kk = need / seg
                tc = lt + (t - lt) * kk
                xc = lx + (x - lx) * kk
                yc = ly + (y - ly) * kk
                yield xc, yc, s.radius_at(tc) * k, tc
                lx, ly, lt = xc, yc, tc
                seg -= need
                acc = 0.0
            acc += seg
            lx, ly, lt = x, y, t
        if acc > 0.0 or lx != x1 or ly != y1:   # С…РІРѕСЃС‚: С‚РѕС‡РЅР°СЏ С‚РµРєСѓС‰Р°СЏ РїРѕР·Р°
            yield x1, y1, s.radius_at(t1) * k, t1

    def _blade_sweep(self, mx, my, now, t0=None, prev=None):
        """Р›РµР·РІРёРµ РЅР° РѕС‚СЂРµР·РєРµ (prev -> С‚РµРєСѓС‰Р°СЏ С‚РѕС‡РєР°) Р·Р° РёРЅС‚РµСЂРІР°Р» [t0, now].

        Р’ РіР»Р°РІРЅРѕРј С†РёРєР»Рµ СЌС‚Рѕ РћР”РРќ РџРћР”РЁРђР“ 200 Р“С†: prev -- РїРѕР·РёС†РёСЏ Р»РµР·РІРёСЏ РЅР°
        РјРѕРјРµРЅС‚ t0, РёРЅС‚РµСЂРїРѕР»РёСЂРѕРІР°РЅРЅР°СЏ РјРµР¶РґСѓ РєР°РґСЂР°РјРё, РїРѕСЌС‚РѕРјСѓ Р»РµР·РІРёРµ РёРґС‘С‚ РїРѕ
        РЅР°СЃС‚РѕСЏС‰РµРјСѓ РїСѓС‚Рё РјС‹С€Рё, Р° РЅРµ РѕРґРЅРѕР№ РїСЂСЏРјРѕР№ Р·Р° РІРµСЃСЊ РєР°РґСЂ. Р•СЃР»Рё prev=None
        (РѕРґРёРЅРѕС‡РЅС‹Р№ РјР°С…, С‚Р°Рї-С‚РµСЃС‚С‹) -- Р±РµСЂС‘Рј РїРѕР·РёС†РёСЋ РїСЂРѕС€Р»РѕРіРѕ РєР°РґСЂР° Рё СЂРёСЃСѓРµРј
        СЃР»РµРґ; РІ С†РёРєР»Рµ РїРѕРґС€Р°РіРѕРІ СЃР»РµРґ СЃС‚Р°РІРёС‚СЃСЏ РѕРґРёРЅ СЂР°Р· Р·Р° РєР°РґСЂ (СЃРј. update).

        Р›РµР·РІРёРµ РїСЂРѕРІРµСЂСЏРµС‚СЃСЏ РїСЂРѕС‚РёРІ С†РµРїРѕС‡РєРё С…РёС‚Р±РѕРєСЃРѕРІ РІРґРѕР»СЊ РїСѓС‚Рё СЃС„РµСЂС‹ Р·Р° СЌС‚РѕС‚
        РёРЅС‚РµСЂРІР°Р» (РєР°Р¶РґС‹Рµ HB_STEP = 5 px). РҐРёС‚Р±РѕРєСЃ Р§Р•РЎРўРќР«Р™: СЂРѕРІРЅРѕ СЂР°РґРёСѓСЃ СЃС„РµСЂС‹
        r = radius_at, Р±РµР· РєРѕСЌС„С„РёС†РёРµРЅС‚РѕРІ Р·Р°РїР°СЃР°. Р РµР· СЂРѕР¶РґР°РµС‚ РІР·СЂС‹РІ Рё РѕР±Р»РѕРјРєРё
        РЎРўР РћР“Рћ РІ С†РµРЅС‚СЂРµ СЃС„РµСЂС‹ (s.x, s.y) РЅР° РјРѕРјРµРЅС‚ СЃСѓР±-С‚РёРєР° -- СЃРј. _slice.
        """
        if prev is None:
            last = self._last_mouse
            self._last_mouse = (mx, my)
            if last is None or (last[0] == mx and last[1] == my):
                return
            # СЃР»РµРґ Р»РµР·РІРёСЏ: СЃРµРіРјРµРЅС‚ РґРІРёР¶РµРЅРёСЏ РјС‹С€Рё, Р¶РёРІС‘С‚ TRAIL_LIFE (0.2 СЃ)
            self.fx.add_trail(last[0], last[1], mx, my, life=TRAIL_LIFE,
                              orange_stream=(self._stream_active and self._buff_t <= 0.0),
                              tip=self._trail_tip())
        else:
            last = prev
            if last[0] == mx and last[1] == my:
                return
        sweep_ang = math.atan2(my - last[1], mx - last[0])
        if t0 is None:
            t0 = now                         # РЅРµС‚ РїСЂРѕС€Р»РѕРіРѕ РІСЂРµРјРµРЅРё -> С‚РѕС‡РєР°
        for s in list(self._active):
            if not s.sliceable(now):
                continue
            for cx, cy, r, ts in self._hb_samples(s, t0, now):
                # РҐРРўР‘РћРљРЎ = СЂРѕРІРЅРѕ РІРёР·СѓР°Р»СЊРЅС‹Р№ СЂР°РґРёСѓСЃ СЃС„РµСЂС‹ r (radius_at(now)),
                # РЅРёРєР°РєРёС… Р·Р°РїР°СЃРѕРІ: Р»РµР·РІРёРµ РЅРµ РєРѕСЃРЅСѓР»РѕСЃСЊ РґРёСЃРєР° -- РїСЂРѕРјР°С…
                d = _seg_circle_dist(last[0], last[1], mx, my, cx, cy)
                if d > r + SWIPE_TOL:
                    continue
                print('[HIT] РґРѕ С†РµРЅС‚СЂР° %.1f px @ %+.0f РјСЃ (РґРёСЃРє %.0f,%.0f '
                      '| Р»РµР·РІРёРµ %.0f,%.0f->%.0f,%.0f | r=%.1f)'
                      % (d, (now - s.hit_time) * 1000.0, cx, cy,
                         last[0], last[1], mx, my, r))
                # СЃРєРѕСЂРѕСЃС‚СЊ Р»РµР·РІРёСЏ РІ РјРѕРјРµРЅС‚ СѓРґР°СЂР° (px/СЃ) -> РёРЅРµСЂС†РёСЏ РѕСЃРєРѕР»РєРѕРІ РєСѓР±РёРєР°
                span = now - t0
                if span > 0.0:
                    vel_x = (mx - last[0]) / span
                    vel_y = (my - last[1]) / span
                else:
                    vel_x = vel_y = 0.0
                self._slice(s, now, angle=sweep_ang, vel_x=vel_x, vel_y=vel_y)
                break

    def _slice(self, sphere, now, angle=None, vel_x=0.0, vel_y=0.0):
        """Р Р°Р·СЂРµР·: РІР·СЂС‹РІ Рё РѕР±Р»РѕРјРєРё -- РЎРўР РћР“Рћ РёР· С†РµРЅС‚СЂР° СЃС„РµСЂС‹.

        РќРёРєР°РєРёС… <С‚РѕС‡РµРє СЂРµР·Р°>: РїРѕР·РёС†РёСЏ Р±РµСЂС‘С‚СЃСЏ РЅР°РїСЂСЏРјСѓСЋ Сѓ СЃС„РµСЂС‹, РїСЂРёРІРµРґС‘РЅРЅРѕР№ Рє
        РјРѕРјРµРЅС‚Сѓ СЃСѓР±-С‚РёРєР° now -- СЌС‚Рѕ СЂРѕРІРЅРѕ С‚Рѕ, С‡С‚Рѕ РёРіСЂРѕРє РІРёРґРёС‚ РЅР° СЌРєСЂР°РЅРµ РІ СЌС‚РѕС‚
        РјРёРі.

        vel_x / vel_y вЂ” СЃРєРѕСЂРѕСЃС‚СЊ РјС‹С€Рё/Р»РµР·РІРёСЏ РІ РјРѕРјРµРЅС‚ СѓРґР°СЂР° (px/СЃ);
        РїРµСЂРµРґР°С‘С‚СЃСЏ РІ fx.emit_cube РєР°Рє РёРЅРµСЂС†РёСЏ РѕСЃРєРѕР»РєРѕРІ РєСѓР±РёРєР°.
        """
        if getattr(sphere, 'is_neutron', False):
            # Нейтронная звезда: коллапс при касании лезвием.
            self._neutron_collapse(sphere, now, empowered=(self._buff_t > 0.0))
            return
        sphere.update_pos(now)      # С†РµРЅС‚СЂ СЃС„РµСЂС‹ Р’ РњРћРњР•РќРў Р Р•Р—Рђ (= РєР°Рє РЅР° СЌРєСЂР°РЅРµ)
        sphere.die(now)
        self._remove(sphere)        # РІРёРґР¶РµС‚ СѓР±РёСЂР°РµРј, Р·РІРµР·РґР° РіР°СЃРЅРµС‚ РІ fx
        dt = abs(now - sphere.hit_time)
        power = (1.0 if dt <= HIT_WIN_300
                 else (0.8 if dt <= HIT_WIN_100 else 0.6))
        self._combo += 1
        self._nhit += 1
        self._best_combo = max(self._best_combo, self._combo)
        col = _sphere_rgb(sphere)   # С†РІРµС‚ СЌС„С„РµРєС‚Р° = С†РІРµС‚ СЂР°Р·СЂСѓР±Р»РµРЅРЅРѕР№ Р·РІРµР·РґС‹
        self._last_cut_rgb = tuple(col)      # С†РІРµС‚ РїРѕСЃР»РµРґРЅРµР№ СЃР±РёС‚РѕР№ С„РёРіСѓСЂС‹
        if getattr(sphere, 'is_red_dwarf', False):
            self._add_score(50)              # Красный карлик: бонусные 50 очков
            regen_pts = 50
        else:
            self._add_score(SCORE_PER_CUT)   # РѕС‡РєРё -- С‚РѕР»СЊРєРѕ СЃС‡С‘С‚ СЃРІРµСЂС…Сѓ
            regen_pts = SCORE_PER_CUT
        self._hp_regen_pts += regen_pts
        while self._hp_regen_pts >= 50:
            self._hp_regen_pts -= 50
            self.hp = min(self.max_hp, self.hp + 20.0)
        self._update_hp_bar()
        px, py = float(sphere.x), float(sphere.y)   # РЎРўР РћР“Рћ С†РµРЅС‚СЂ СЃС„РµСЂС‹
        r = float(sphere.radius_at(now))            # РµС‘ СЂР°РґРёСѓСЃ РІ СЌС‚РѕС‚ РєР°РґСЂ
        self._update_mult(px, py, col)              # СЃРµСЂРёСЏ: С‚РѕР»СЊРєРѕ СЃС‡С‘С‚С‡РёРє
        if sphere.figure == 'cube':
            try:
                self.fx.emit_cube(px, py, size=r, color=col, power=power,
                                  grid=sphere.grid, yaw=sphere.cube_yaw(now),
                                  pitch=sphere.cube_pitch(now),
                                  vel_x=vel_x, vel_y=vel_y)
            except Exception as e:
                import traceback
                traceback.print_exc()
                print(f"[EMIT_CUBE CRASH] x={px} y={py} size={r} power={power} grid={sphere.grid}")
        elif sphere.figure == 'water':
            # РїСѓР·С‹СЂСЊ Р»РѕРїР°РµС‚СЃСЏ: СЃР»СѓС‡Р°Р№РЅС‹Р№ РІСЃРїР»РµСЃРє СЃС‚СЂСѓР№ Рё РєР°РїРµР»СЊ,
            # РєСЂСѓРїРЅС‹Рµ РєР°РїР»Рё РїР°РґР°СЋС‚ РЅР° РїРѕР», СЂР°СЃС‚РµРєР°СЋС‚СЃСЏ Рё С‚Р°СЋС‚
            self.fx.emit_water(px, py, color=col, power=power, radius=r)
        else:
            self.fx.emit_slice(px, py, color=col, power=power, radius=r)
            # Р“РћР РР—РћРќРўРђР›Р¬РќР«Р™ СЃСЂРµР· СЃ СѓРєР»РѕРЅРѕРј (~200В°): РїРѕР»РѕРІРёРЅРєРё СЂР°Р·СЉРµР·Р¶Р°СЋС‚СЃСЏ
            # РІ СЃС‚РѕСЂРѕРЅС‹ РІРґРѕР»СЊ Р»РёРЅРёРё СЃСЂРµР·Р°, Р·Р°С‚РµРј РїР°РґР°СЋС‚ РІРЅРёР· (РіСЂР°РІРёС‚Р°С†РёСЏ)
            self.fx.slice_halves(px, py, radius=r,
                                 color=col, angle=CUT_ANGLE, power=power)
        if self._combo and self._combo % PERFECT_AT == 0:
            # СЃРµСЂРёСЏ РёР· PERFECT_AT РїРѕРїР°РґР°РЅРёР№ РїРѕРґСЂСЏРґ: РІРѕР»РЅР° РЅР° РІРµСЃСЊ СЌРєСЂР°РЅ;
            # С†РІРµС‚РѕРј СЌС‚РѕР№ СЃР±РёС‚РѕР№ СЃС„РµСЂС‹ РѕРєСЂР°СЃРёС‚СЃСЏ Рё РЅР°РґРїРёСЃСЊ PERFECT!
            self._perfect(px, py, col)

    def _neutron_collapse(self, s, now, empowered):
        """Коллапс нейтронной звезды: яркая фиолетово-белая вспышка на весь экран
        и разрез/разлёт всех активных сфер."""
        # Звук смерти от нейтронной звезды
        _sdir = os.path.dirname(os.path.abspath(__file__))
        _snd_paths = [os.path.join(_sdir, 'neutronexp.mp3'), os.path.join(_sdir, 'sfx', 'neutronexp.mp3')]
        _snd = None
        for _p in _snd_paths:
            if os.path.exists(_p):
                if platform != 'android':
                    from audio_engine import play_sfx_pc
                    play_sfx_pc(_p, getattr(self, 'volume', 1.0))
                    break
                from kivy.core.audio import SoundLoader
                _snd = SoundLoader.load(_p)
                if _snd is not None:
                    break
        if _snd is not None:
            if getattr(_snd, 'state', '') == 'play':
                _snd.stop()
            _snd.volume = getattr(self, 'volume', 1.0)
            _snd.play()
        nx, ny = float(s.x), float(s.y)

        # Вспышка коллапса на весь экран: волна (emit_perfect_ring) + ядерная вспышка
        self.fx.emit_perfect_ring(nx, ny, color=(0.85, 0.35, 1.0))
        self.fx._spawn(1, nx, ny, speed=(0.0, 0.0),
                       life=(0.15, 0.25),
                       size=(_sc(70.0), _sc(110.0)),
                       color=(1.0, 1.0, 1.0), strength=2.0, shape=SHAPE_FLASH)

        # Удаляем саму нейтронную звезду из активных
        if s in self._active:
            self._active.remove(s)
        self._remove(s)

        # Эффектный взрыв нейтронной звезды: 3 ударных кольца + радиальный разлёт плазмы
        self.fx.emit_perfect_ring(nx, ny, color=(1.0, 0.9, 1.0))
        Clock.schedule_once(lambda dt: self.fx.emit_perfect_ring(nx, ny, color=(0.75, 0.2, 1.0)), 0.14)
        Clock.schedule_once(lambda dt: self.fx.emit_perfect_ring(nx, ny, color=(0.75, 0.2, 1.0)), 0.28)
        # Плотный радиальный разлёт фиолетово-белых плазменных искр из центра звезды
        for _ in range(6):
            self.fx.emit_slice(nx, ny, color=(0.75, 0.2, 1.0), power=1.5, radius=_sc(70.0))
            self.fx.emit_slice(nx, ny, color=(1.0, 0.9, 1.0), power=1.0, radius=_sc(50.0))

        if empowered:
            # INCREDIBLE активен: режем все остальные сферы с очками, +100 за нейтронную звезду
            self._add_score(100)
            for other in list(self._active):
                if other is s:
                    continue
                if getattr(other, 'is_neutron', False):
                    continue
                self._slice(other, now)
        else:
            # Обычный режим: стоп спавна, состояние коллапса, разлёт всех сфер
            # без начисления очков и без потери ХП
            self.state = 'collapsing'
            for other in list(self._active):
                if other is s:
                    continue
                if getattr(other, 'is_neutron', False):
                    continue
                ocol = _sphere_rgb(other)
                orad = other.radius_at(now)
                self.fx.emit_slice(other.x, other.y, color=ocol, power=1.0, radius=orad)
                self.fx.slice_halves(other.x, other.y, radius=orad,
                                     color=ocol, angle=CUT_ANGLE, power=1.0)
                if other in self._active:
                    self._active.remove(other)
                self._remove(other)
            # Через 1.3 с — проверка автоповтора / меню поражения
            Clock.schedule_once(lambda dt: self._death_delayed(), 1.3)

    def float_text(self, text, x, y, rgb=None, font=_sc(40), life=None,
                   anchor='center', bold=True):
        """РџР»Р°РІР°СЋС‰Р°СЏ РЅР°РґРїРёСЃСЊ РІ С‚РѕС‡РєРµ (x, y) РёРіСЂРѕРІРѕРіРѕ РїРѕР»СЏ -- СѓРЅРёРІРµСЂСЃР°Р»СЊРЅС‹Р№ С…РµР»РїРµСЂ.

        РљРћР“Р”Рђ РќРђР”Рћ РџР РР’РЇР—РђРўР¬ РўР•РљРЎРў Рљ РњР•РЎРўРЈ РќРђ Р­РљР РђРќР• -- Р·РѕРІРё СЌС‚РѕС‚ РјРµС‚РѕРґ.
        x, y -- РєРѕРѕСЂРґРёРЅР°С‚С‹ Р РћР”РРўР•Р›РЇ (GameWidget): С‚Рµ Р¶Рµ, С‡С‚Рѕ Сѓ СЃС„РµСЂ Рё РєСѓСЂСЃРѕСЂР°,
        Р»РµРІС‹Р№-РЅРёР¶РЅРёР№ СѓРіРѕР» = (0, 0). Р‘РµСЂСѓС‚СЃСЏ РџР РЇРњРћ РѕС‚ СЃР±РёС‚РѕР№ С„РёРіСѓСЂС‹, Р±РµР·
        to_window() Рё РїСЂРѕС‡РёС… РїСЂРµРѕР±СЂР°Р·РѕРІР°РЅРёР№.

        Р–РЃРЎРўРљРР• РџР РђР’РР›Рђ Kivy РґР»СЏ FloatLayout (С‡С‚РѕР±С‹ С‚РµРєСЃС‚ РЅРµ Р»РёРї Рє (0, 0)):
          1) size_hint=(None, None) -- РёРЅР°С‡Рµ FloatLayout СЂР°СЃС‚СЏРЅРµС‚ РІРёРґР¶РµС‚, Рё
             С‚РµРєСЃС‚ В«СѓРµРґРµС‚В» РІ СѓРіРѕР» СЂР°СЃС‚СЏРЅСѓС‚РѕРіРѕ Р±РѕРєСЃР°;
          2) РЇР’РќР«Р™ СЂР°Р·РјРµСЂ size=(w, h) -- С„РёРєСЃРёСЂСѓРµРј РєРѕРЅРµС‡РЅС‹Рµ w/h (BevelLabel СЃР°Рј
             СЃС‡РёС‚Р°РµС‚ РёС… РїРѕРґ С‚РµРєСЃС‚; РµСЃР»Рё СЂР°Р·РјРµСЂ РµС‰С‘ РЅРµ РїСЂРѕСЃС‡РёС‚Р°РЅ -- СЂР°Р·СѓРјРЅС‹Р№
             РјРёРЅРёРјСѓРј, С‡С‚РѕР±С‹ width/height РЅРµ Р±С‹Р»Рё РЅСѓР»РµРІС‹РјРё РїСЂРё С†РµРЅС‚СЂРѕРІРєРµ);
          3) РїРѕР·РёС†РёСЏ -- С‡РµСЂРµР· center=(cx, cy), Р° РќР• С‡РµСЂРµР· pos: С†РµРЅС‚СЂ РЅР°РґРїРёСЃРё
             С‚РѕРіРґР° РІСЃРµРіРґР° С‚РѕС‡РЅРѕ РІ (x, y), РЅРµР·Р°РІРёСЃРёРјРѕ РѕС‚ РµС‘ СЂР°Р·РјРµСЂР°.
        anchor Р·Р°РґР°С‘С‚ СЃРјС‹СЃР» (x, y):
            'center'     -- С†РµРЅС‚СЂ РЅР°РґРїРёСЃРё (РєР°Рє PERFECT РІ С‚РѕС‡РєРµ СЃСЂРµР·Р°);
            'topleft'    -- (x, y) = Р»РµРІС‹Р№ Р’Р•Р РҐРќРР™ СѓРіРѕР» (РґР»СЏ HUD/СЃС‡С‘С‚Р°);
            'topright'   -- РїСЂР°РІС‹Р№ РІРµСЂС…РЅРёР№ СѓРіРѕР»;
            'bottomleft' -- Р»РµРІС‹Р№ РЅРёР¶РЅРёР№ СѓРіРѕР»;
            'bottomright'-- РїСЂР°РІС‹Р№ РЅРёР¶РЅРёР№ СѓРіРѕР».
        life -- С‡РµСЂРµР· СЃРєРѕР»СЊРєРѕ СЃРµРєСѓРЅРґ РЅР°РґРїРёСЃСЊ СЃР°РјР° СѓРґР°Р»РёС‚СЃСЏ (None = РІРёСЃРёС‚).
        """
        # (1) size_hint Р’Р«РљР›СЋС‡РµРЅ -- FloatLayout РЅРµ Р±СѓРґРµС‚ РЅРё СЂР°СЃС‚СЏРіРёРІР°С‚СЊ, РЅРё
        #     СЃР¶РёРјР°С‚СЊ РІРёРґР¶РµС‚.
        lbl = BevelLabel(text=text, rgb=(rgb or PERFECT_RGB), font=font,
                         size_hint=(None, None), bold=bold, italic=True)
        # Р¤РѕСЂСЃРёСЂСѓРµРј РїРµСЂРµСЃС‡С‘С‚ СЂР°Р·РјРµСЂР° РЎР•Р™Р§РђРЎ (BevelLabel -- РєР°СЃС‚РѕРјРЅС‹Р№ Widget, Сѓ
        # РЅРµРіРѕ РЅРµС‚ texture_update(); РµРіРѕ РІРЅСѓС‚СЂРµРЅРЅРёР№ _build() СЂРµРЅРґРµСЂРёС‚ С‚РµРєСЃС‚СѓСЂСѓ
        # Рё РІС‹СЃС‚Р°РІР»СЏРµС‚ self.size -- С‚РѕР»СЊРєРѕ С‚РѕРіРґР° width/height СЂРµР°Р»СЊРЅС‹Рµ).
        if hasattr(lbl, '_build'):
            lbl._build()
        w = lbl.width if lbl.width > 1.0 else max(1.0, len(text) * font * 0.62)
        h = lbl.height if lbl.height > 1.0 else font * 1.7
        lbl.size = (w, h)

        # Р–РЃРЎРўРљРђРЇ РїСЂРёРІСЏР·РєР°: РґРµСЂР¶РёРј С†РµРЅС‚СЂ РІ (x, y) РїСЂРё Р›Р®Р‘РћРњ РёР·РјРµРЅРµРЅРёРё size/pos
        # РІРёРґР¶РµС‚Р°. Р•СЃР»Рё РІРЅСѓС‚СЂРµРЅРЅСЏСЏ РіСЂР°С„РёРєР° BevelLabel СЃР±СЂРѕСЃРёС‚ pos РІ (0, 0) РїСЂРё
        # РїРµСЂРµСЂРёСЃРѕРІРєРµ canvas -- Kivy РїРµСЂРµС…РІР°С‚РёС‚ РёР·РјРµРЅРµРЅРёРµ pos Рё РјРіРЅРѕРІРµРЅРЅРѕ
        # РІРµСЂРЅС‘С‚ РЅР°РґРїРёСЃСЊ РІ С‚РѕС‡РєСѓ СЃСЂРµР·Р°. (center Р·Р°РґР°С‘С‚ pos; same-value guard
        # Kivy РіР°СЃРёС‚ РїРѕРІС‚РѕСЂРЅС‹Р№ СЃСЂР°Р±Р°С‚С‹РІР°РЅРёРµ -- СЂРµРєСѓСЂСЃРёРё РЅРµС‚, СЃС…РѕРґРёС‚СЃСЏ Р·Р° 1-2
        # С€Р°РіР°.) РљРѕРѕСЂРґРёРЅР°С‚С‹ -- РѕС‚ СЃР±РёС‚РѕР№ С„РёРіСѓСЂС‹ РІ СЃРёСЃС‚РµРјРµ СЂРѕРґРёС‚РµР»СЏ (GameWidget).
        def force_position(instance, _value):
            if anchor == 'center':
                instance.center = (float(x), float(y))
            elif anchor == 'topleft':
                instance.center = (float(x) + w * 0.5, float(y) - h * 0.5)
            elif anchor == 'topright':
                instance.center = (float(x) - w * 0.5, float(y) - h * 0.5)
            elif anchor == 'bottomright':
                instance.center = (float(x) - w * 0.5, float(y) + h * 0.5)
            else:  # bottomleft
                instance.center = (float(x) + w * 0.5, float(y) + h * 0.5)

        lbl.bind(size=force_position, pos=force_position)
        force_position(lbl, None)          # СЃС‚Р°РІРёРј СЃСЂР°Р·Сѓ
        self.add_widget(lbl)

        if life:
            def _drop(_dt, _l=lbl):
                try:
                    if _l.parent is not None:
                        _l.parent.remove_widget(_l)
                except Exception:                   # noqa: BLE001
                    pass
            Clock.schedule_once(_drop, float(life))
        return lbl

    def _perfect(self, cx, cy, color=None):
        """PERFECT: РІРѕР»РЅР° РЅР° РІРµСЃСЊ СЌРєСЂР°РЅ + РЅР°РґРїРёСЃСЊ Р¦Р’Р•РўРћРњ РїРѕСЃР»РµРґРЅРµР№ СЃР±РёС‚РѕР№ СЃС„РµСЂС‹.

        color -- rgb СЂР°Р·СЂСѓР±Р»РµРЅРЅРѕР№ СЃС„РµСЂС‹ (РёР· _slice). РќР°СЃР»РµРґСѓРµРј РµРіРѕ: СЃРёРЅСЏСЏ
        СЃС„РµСЂР° -> СЃРёРЅРёР№ РЅРµРѕРЅ РЅР°РґРїРёСЃРё, С„РёРѕР»РµС‚РѕРІР°СЏ -> С„РёРѕР»РµС‚РѕРІС‹Р№ Рё С‚.Рґ.
        Р’ RGBA: Р°Р»СЊС„Р° = 1.0, Р° Р·Р°С‚СѓС…Р°РЅРёРµ (opacity 1.0 -> 0.0) РёРґС‘С‚ С‡РµСЂРµР·
        widget.opacity РІ impact() -- С†РІРµС‚ СЌС‚РѕРјСѓ РЅРµ РјРµС€Р°РµС‚.
        РљРѕР»СЊС†Рѕ-РІРѕР»РЅР° РѕСЃС‚Р°С‘С‚СЃСЏ С„РёСЂРјРµРЅРЅС‹Рј Р·РµР»С‘РЅС‹Рј PERFECT_RGB.
        """
        if self._is_android_mode():
            return
        col = tuple(color)[:3] if color else tuple(self._last_cut_rgb)[:3]
        self.last_perfect_color = (col[0], col[1], col[2], 1.0)   # RGBA
        self.fx.emit_perfect_ring(cx, cy, color=PERFECT_RGB)
        print('[PERFECT] СЃРµСЂРёСЏ x%d | С†РІРµС‚ РЅР°РґРїРёСЃРё RGB=(%.2f, %.2f, %.2f)'
              % (self._combo, col[0], col[1], col[2]))
        # РЅР°РґРїРёСЃСЊ -- Р РћР’РќРћ С‚Р°Рј, РіРґРµ СЃР±РёР»Рё С„РёРіСѓСЂСѓ (cx, cy = С†РµРЅС‚СЂ СЃС„РµСЂС‹ РІ РјРѕРјРµРЅС‚
        # СЂРµР·Р°). РџРѕР·РёС†РёСЋ РІРёРґР¶РµС‚Р° РґРµСЂР¶РёРј РІ С‚РѕС‡РєРµ СЃСЂРµР·Р° С‡РµСЂРµР· center= РІ float_text();
        # С€РµР№РґРµСЂРЅС‹Р№ СЃР»РѕР№ РѕС‚СЂРёСЃРѕРІС‹РІР°РµС‚СЃСЏ РѕС‚РЅРѕСЃРёС‚РµР»СЊРЅРѕ self.pos Р°РІС‚РѕРјР°С‚РёС‡РµСЃРєРё.
        lbl = self.float_text(PERFECT_TEXT, cx, cy,
                              rgb=self.last_perfect_color, font=_sc(35),
                              life=PERFECT_TEXT_T, anchor='center')
        # В«СѓРґР°СЂ РІ СЌРєСЂР°РЅВ»: Р°РєРєСѓСЂР°С‚РЅС‹Р№ РІСЃРїР»РµСЃРє РјР°СЃС€С‚Р°Р±Р° 1.0 -> 1.15 -> 1.0 Р·Р° 0.08 СЃ,
        # Р·Р°С‚РµРј РїР»Р°РІРЅРѕРµ Р·Р°С‚СѓС…Р°РЅРёРµ opacity 1.0 -> 0.0 СЂРѕРІРЅРѕ Рє РєРѕРЅС†Сѓ life=PERFECT_TEXT_T
        # (font_size С„РёРєСЃРёСЂРѕРІР°РЅ, Р±РµР· СЂРµР·РєРёС… РїСЂС‹Р¶РєРѕРІ СЂР°Р·РјРµСЂР°).
        if hasattr(lbl, 'impact'):
            lbl.impact()
        # РєР°Р¶РґР°СЏ СЏС‡РµР№РєР° Р±Р°СЂР° -- РѕРґРёРЅ PERFECT; РїРѕР»РЅС‹Р№ Р±Р°СЂ РІРєР»СЋС‡Р°РµС‚ INCREDIBLE
        self._bar += 1.0
        if self._bar >= PERFECT_BAR_N and self._buff_t <= 0.0:
            self._buff_t = INCREDIBLE_T
            self._bar = float(PERFECT_BAR_N)    # Р±Р°СЂ СѓС‚РµРєР°РµС‚ РІ update()
            print('[INCREDIBLE] СѓСЃРєРѕСЂРµРЅРЅС‹Р№ СЂРµР¶РёРј РЅР° %.0f СЃ' % INCREDIBLE_T)
        else:
            self._bar = min(self._bar, float(PERFECT_BAR_N))
        self._bar_w.set_value(self._bar, color=PERFECT_RGB)

    def _add_score(self, n=SCORE_PER_CUT):
        """РќР°С‡РёСЃР»РёС‚СЊ РѕС‡РєРё Р·Р° СЂР°Р·СЂРµР·Р°РЅРЅСѓСЋ С„РёРіСѓСЂСѓ Рё РѕР±РЅРѕРІРёС‚СЊ СЃС‡С‘С‚ СЃРІРµСЂС…Сѓ."""
        self._score += n
        self._score_lbl.text = '%d' % self._score

    def _update_mult(self, px, py, rgb):
        """РЎРµСЂРёСЏ РїРѕРїР°РґР°РЅРёР№: С‚РѕР»СЊРєРѕ СЃС‡С‘С‚С‡РёРє, Р‘Р•Р— РЅР°РґРїРёСЃРµР№ РЅР° СЌРєСЂР°РЅРµ.

        РЎС‡С‘С‚С‡РёРє РїСЂРѕРґРѕР»Р¶Р°РµС‚ СЃС‡РёС‚Р°С‚СЊСЃСЏ (РѕРЅ РЅСѓР¶РµРЅ РґР»СЏ PERFECT/INCREDIBLE), РЅРѕ РЅР°
        СЌРєСЂР°РЅРµ РЅРµ СЂРёСЃСѓРµС‚СЃСЏ РЅРёС‡РµРіРѕ.
        """
        if self._is_android_mode():
            return

    def _break_streak(self, rgb=None):
        """РЎРµСЂРёСЏ РѕР±РѕСЂРІР°Р»Р°СЃСЊ: РїСЂРѕСЃС‚Рѕ РѕР±РЅСѓР»СЏРµРј СЃС‡С‘С‚С‡РёРє СЃРµСЂРёРё."""
        self._combo = 0

    def _cut_k(self):
        """РњРЅРѕР¶РёС‚РµР»СЊ СЂР°РґРёСѓСЃР° СЃСЂР°Р±Р°С‚С‹РІР°РЅРёСЏ СЃСЂРµР·Р°: РІСЃРµРіРґР° Р‘РђР—РћР’Р«Р™ (1.0).

        Р’ INCREDIBLE СЂР°РґРёСѓСЃ РќР• СЂР°СЃС‚С‘С‚ (РІРµСЂРЅСѓР»Рё Рє РѕР±С‹С‡РЅРѕРјСѓ): СѓСЃРёР»РµРЅРёРµ СЂРµР¶РёРјР° --
        <СЃРІР°СЂРєР°> РЅР° РєРѕРЅС†Рµ СЃР»РµРґР°, РµС‘ РёСЃРєСЂС‹ СЂРµР¶СѓС‚ СЃС„РµСЂС‹ РїСЂРё РєР°СЃР°РЅРёРё
        (СЃРј. _spark_cuts). РўР°Рє С…РёС‚Р±РѕРєСЃ Р»РµР·РІРёСЏ РѕСЃС‚Р°С‘С‚СЃСЏ С‡РµСЃС‚РЅС‹Рј РІ Р»СЋР±РѕРј СЂРµР¶РёРјРµ.
        """
        return INCREDIBLE_K

    def _trail_tip(self):
        """Р¦РІРµС‚ <СЃРІР°СЂРєРё> РЅР° РєРѕРЅС†Рµ СЃР»РµРґР° (Р¶С‘Р»С‚С‹Р№) РІРѕ РІСЂРµРјСЏ INCREDIBLE."""
        return INCREDIBLE_RGB if self._buff_t > 0.0 else None

    def _spark_cuts(self, now):
        """РРЎРљР Р« РЎР’РђР РљР Р Р•Р–РЈРў: Р¶РёРІР°СЏ РёСЃРєСЂР° РєРѕСЃРЅСѓР»Р°СЃСЊ СЃС„РµСЂС‹ -- СЃС„РµСЂР° СЂР°Р·СЂРµР·Р°РЅР°.

        РџСЂРѕРІРµСЂРєР° С‡РµСЃС‚РЅР°СЏ: СЂР°СЃСЃС‚РѕСЏРЅРёРµ РјРµР¶РґСѓ С†РµРЅС‚СЂР°РјРё <= СЂР°РґРёСѓСЃ СЃС„РµСЂС‹ +
        РїРѕР»СѓСЂР°Р·РјРµСЂ РёСЃРєСЂС‹ (РёСЃРєСЂР° РєРѕСЂРѕС‚РєР°СЏ -- СЂРµР¶РµС‚ РІРїР»РѕС‚РЅСѓСЋ Рє СЃР»РµРґСѓ Р»РµР·РІРёСЏ).
        Р Р°Р±РѕС‚Р°РµС‚ СЂРѕРІРЅРѕ РїРѕРєР° РµСЃС‚СЊ РёСЃРєСЂС‹, С‚Рѕ РµСЃС‚СЊ РІ INCREDIBLE; СЂРµР· РёРґС‘С‚ С‚РµРј Р¶Рµ
        РїСѓС‚С‘Рј, С‡С‚Рѕ СЃРІР°Р№Рї (_slice): РІР·СЂС‹РІ, РїРѕР»РѕРІРёРЅРєРё, PERFECT-СЃРµСЂРёСЏ.
        """
        if self._is_android_mode():
            return
        pts = self.fx.weld_points()
        if not pts:
            return
        for s in list(self._active):
            if not s.sliceable(now):
                continue
            r = s.radius_at(now)
            for sx, sy, sr in pts:
                d = math.hypot(s.x - sx, s.y - sy)
                if d <= r + sr:
                    print('[HIT] РёСЃРєСЂР° СЃРІР°СЂРєРё: РґРѕ С†РµРЅС‚СЂР° %.1f px '
                          '(СЃС„РµСЂР° r=%.1f, РёСЃРєСЂР° %.1f)' % (d, r, sr))
                    if getattr(s, 'is_neutron', False):
                        self._neutron_collapse(s, now, empowered=(self._buff_t > 0.0))
                        return
                    self._slice(s, now)

    # --- С‚Р°С‡-РѕР±СЂР°Р±РѕС‚С‡РёРє: РўРђРџ С‚РѕР¶Рµ СЂРµР¶РµС‚ --------------------------------------
    def on_touch_down(self, touch):
        if not self.active:             # РѕС‚РєСЂС‹С‚Рѕ РјРµРЅСЋ -- РёРіСЂСѓ РЅРµ С‚СЂРѕРіР°РµРј
            return False
        if self.is_paused:
            # РїР°СѓР·Р°: С‚Р°С‡Рё Р»РѕРІРёС‚ РўРћР›Р¬РљРћ РѕРєРЅРѕ РїР°СѓР·С‹; РєР»РёРє РјРёРјРѕ РєРЅРѕРїРѕРє -- РёРіРЅРѕСЂ
            # (СЃС„РµСЂС‹ РІ РїР°СѓР·Рµ РЅРµ СЂРµР¶РµРј, СЃР»СѓС‡Р°Р№РЅРѕ РЅРµ СЂРµР·СЋРјРёРј)
            return super().on_touch_down(touch)
        # С€РµСЃС‚РµСЂС‘РЅРєР° РїР°СѓР·С‹ (РїСЂР°РІС‹Р№ РІРµСЂС…РЅРёР№ СѓРіРѕР») вЂ” С‚РѕР»СЊРєРѕ РІРѕ РІСЂРµРјСЏ РіРµР№РјРїР»РµСЏ
        if self._gear_hit(touch):
            return True
        if super().on_touch_down(touch):
            return True
        if getattr(touch, 'button', None) not in (None, 'left', 'touch'):
            return False
        if self.state in ('ready', 'paused'):
            self._attempt_recorded = False
            self.start_track()
            return True
        if self.state == 'ended':
            pad = _sc(24.0)
            for btn in getattr(self, '_end_buttons', []):
                # РљРѕРѕСЂРґРёРЅР°С‚С‹ С…РёС‚Р±РѕРєСЃР° РєРЅРѕРїРєРё РІ РѕРєРѕРЅРЅРѕРј РїСЂРѕСЃС‚СЂР°РЅСЃС‚РІРµ РґР»СЏ РєРѕСЂСЂРµРєС‚РЅРѕРіРѕ СЃСЂР°РІРЅРµРЅРёСЏ
                # СЃ touch.x / touch.y (РєРѕС‚РѕСЂС‹Рµ РІ РѕРєРѕРЅРЅС‹С… РєРѕРѕСЂРґРёРЅР°С‚Р°С…).
                bx, by = btn.to_window(btn.x, btn.y)
                bw, bh = btn.size
                if (bx - pad <= touch.x <= bx + bw + pad and
                        by - pad <= touch.y <= by + bh + pad):
                    btn.press()
                    return True
            return True
        if self.state == 'effects':
            # РІРёС‚СЂРёРЅР°: РєР»РёРєРё РїРѕ РїРѕР»СЋ Р»РѕРІРёС‚ РјРµРЅСЋ (С‡РµРєР±РѕРєСЃС‹) -- РґРµРјРѕ РЅРµ С‚СЂРѕРіР°РµРј
            return True
        self._touches[touch.uid] = {'prev': (float(touch.x), float(touch.y)), 'curr': (float(touch.x), float(touch.y))}
        self._try_tap(float(touch.x), float(touch.y))
        return True

    def on_touch_move(self, touch):
        if not self.active:
            return super().on_touch_move(touch)
        if touch.uid in self._touches:
            self._touches[touch.uid]['curr'] = (float(touch.x), float(touch.y))
            return True
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        if touch.uid in self._touches:
            del self._touches[touch.uid]
            return True
        return super().on_touch_up(touch)

    def reset(self):
        """Р—Р°РЅРѕРІРѕ: СЃС‡С‘С‚/РєРѕРјР±Рѕ/СѓРєР°Р·Р°С‚РµР»СЊ/РЅРѕС‚С‹ СЃ РЅСѓР»СЏ."""
        # Записать статистику попытки перед рестартом, в т.ч. при «Повторить»
        # из паузы/экрана поражения, если трек уже Started (_cur_now > 1.0).
        if max(float(getattr(self, 'game_time', None) or 0.0), float(getattr(self, '_cur_now', None) or 0.0)) > 0.5:
            self._record_run_stats(completed=False)
        self._close_all_menus()
        gom = getattr(self, '_game_over_menu', None)
        if gom is not None and gom.parent is not None:
            try:
                self.remove_widget(gom)
            except Exception:
                pass
        self._game_over_menu = None
        for n in list(self._active):
            self._remove(n)
        self._active = []
        self._flow_dir = FlowDirector(timeline=self.level_timeline)  # сброс серий паттернов спавна
        self._stream_spawner.reset()
        self._stream_active = False
        self._last_note_t = None
        self._timeline_checked = False
        self._touches.clear()           # РјСѓР»СЊС‚РёС‚Р°С‡: СЃР±СЂРѕСЃРёС‚СЊ РІСЃРµ РїР°Р»СЊС†С‹
        self._idx = 0
        self.note_pointer = 0
        self._score = 0
        self._combo = 0
        self._best_combo = 0
        self._nmiss = 0
        self._nhit = 0
        self._attempt_recorded = False
        self._is_new_record = False
        self.hp = 100.0
        self.max_hp = 100.0
        self._hp_regen_pts = 0          # Очки за срезы, накопленные для регена щита (+20.0 HP за 50 очков)
        self._last_cut_rgb = PERFECT_RGB   # С†РІРµС‚ РїРѕСЃР»РµРґРЅРµР№ СЃР±РёС‚РѕР№ С„РёРіСѓСЂС‹
        self._mult_lbl = None
        self._score_lbl.text = '0'
        self._clear_float()            # РїР»Р°РІР°СЋС‰РёРµ РЅР°РґРїРёСЃРё -- РїСЂРѕС‡СЊ
        self._clear_end()               # РЅР° С„РёРЅРёС€Рµ РїР°РЅРµР»СЊ -- РїСЂРѕС‡СЊ
        self._bar = 0.0                   # Р±Р°СЂ PERFECT-РѕРІ Рё СЂРµР¶РёРј INCREDIBLE
        self._buff_t = 0.0
        self._bar_w.set_value(0.0, color=PERFECT_RGB)
        self._paused_pos = 0.0
        self._perf_start = time.perf_counter()
        self.start_timestamp = self._perf_start
        self.real_duration = 0.0
        self._arm_text = ''
        self._force_figure = None    # РЅРѕРІР°СЏ РїР°СЂС‚РёСЏ: Р±РµР· С„РѕСЂСЃР° РІРёС‚СЂРёРЅС‹
        # СЃР±СЂРѕСЃ descending-СЃРµСЂРёРё С†РІРµС‚РѕРІ РґР»СЏ РЅРѕРІРѕР№ РїР°СЂС‚РёРё
        self.color_series_limit = 10
        self.color_series_counter = 0
        self.current_series_color = None
        self.color_last_seen = {}
        self.color_pick_no = 0
        self._stop_sound()
        if self._sound is not None:
            try:
                self._sound.play()
            except Exception:
                pass
        self.state = 'playing'
        self._update_hp_bar()

    def _death_delayed(self, _dt=0):
        """После смерти: 0.5 с автоповтор или меню поражения."""
        self._record_run_stats(completed=False)
        if getattr(self, 'auto_retry', False):
            self._auto_restart_attempt()
        else:
            self._trigger_game_over()

    def _auto_restart_attempt(self, _dt=0):
        """Счётчик попыток + мгновенный рестарт с 0.0 с."""
        self._attempt = getattr(self, '_attempt', 0) + 1
        self._attempt_recorded = False
        self.reset()

    def _record_run_stats(self, completed=False):
        """Записать статистику одной попытки в ProgressStore (один раз за запуск)."""
        if self.progress is None:
            from kivy.app import App
            from progress_store import ProgressStore
            app = App.get_running_app()
            self.progress = getattr(app, 'progress', None) or ProgressStore()
        track_key = (self.map_name or (self.track.map_name if getattr(self, 'track', None) else '')).strip().lower().replace('-', '_')
        if not track_key and getattr(self, 'track', None):
            track_key = (getattr(self.track, 'title', '') or '').strip().lower().replace('-', '_')
        if not track_key:
            print('[Progress] SKIPPED:', self._attempt_recorded, self.map_name, self.track)
            return
        if self._attempt_recorded or self.progress is None:
            return
        self._attempt_recorded = True
        cur_t = max(float(getattr(self, 'game_time', None) or 0.0), float(getattr(self, '_cur_now', None) or 0.0))
        progress_pct = 100 if completed else min(
            99, int(round(100.0 * cur_t / max(1.0, float(getattr(self, 'track_duration', 1.0) or 1.0)))))
        total_notes = len(getattr(self, 'level_notes', None) or [])
        denom = max(1, total_notes, int(getattr(self, '_nhit', 0)) + int(getattr(self, '_nmiss', 0)))
        quality_pct = int(round(100.0 * int(getattr(self, '_nhit', 0)) / denom))
        run_score = int(getattr(self, '_score', 0) or 0)
        old_stats = self.progress.get_track_stats(track_key, self.difficulty)
        self._is_new_record = (run_score > int(old_stats.get('best_score', 0))
                               and run_score > 0)
        self.progress.record_attempt(
            track_key, self.difficulty,
            progress_pct, quality_pct,
            run_score, completed)
        print('[Progress] SAVED:', track_key, self.difficulty, progress_pct, quality_pct, run_score, 'to', self.progress.path)

    def _pause_to_main_menu(self):
        """Выход в главное меню из паузы с записью прерванной попытки."""
        if max(float(getattr(self, 'game_time', None) or 0.0), float(getattr(self, '_cur_now', None) or 0.0)) > 0.5:
            self._record_run_stats(completed=False)
        self.hide_pause_menu()
        self.is_paused = False
        super()._pause_to_main_menu()

    # --- РіР»Р°РІРЅС‹Р№ С†РёРєР» --------------------------------------------------------
    def update(self, dt):
        # --- СЃРёСЃС‚РµРјРЅС‹Р№ РєСѓСЂСЃРѕСЂ РјС‹С€Рё РЅР° РџРљ: СЃРєСЂС‹РІР°РµРј РІРѕ РІСЂРµРјСЏ Р°РєС‚РёРІРЅРѕРіРѕ РіРµР№РјРїР»РµСЏ ---
        if platform != 'android':
            if Window.show_cursor:
                Window.show_cursor = False
            if sys.platform.startswith('win'):
                while ctypes.windll.user32.ShowCursor(False) >= 0:
                    pass

        # --- кастомный курсор на паузе / финише ---
        if platform != 'android' and self.active and (self.is_paused or self.state != 'playing'):
            mx, my = Window.mouse_pos
            s = min(Window.width, Window.height) / 720.0
            if self._cursor_group is not None:
                self.canvas.after.remove(self._cursor_group)
            self._cursor_group = InstructionGroup()
            self._cursor_group.add(Color(0.84, 0.87, 0.92, 0.96))
            self._cursor_group.add(Triangle(
                points=[mx, my, mx + 18 * s, my - 4 * s,
                        mx + 11 * s, my - 9 * s]))
            self._cursor_group.add(Color(0.66, 0.70, 0.76, 0.96))
            self._cursor_group.add(Triangle(
                points=[mx, my, mx + 11 * s, my - 9 * s,
                        mx + 13 * s, my - 21 * s]))
            self._cursor_group.add(Color(0.95, 0.98, 1.0, 0.95))
            self._cursor_group.add(Line(
                points=[mx, my, mx + 18 * s, my - 4 * s,
                        mx + 11 * s, my - 9 * s, mx + 13 * s, my - 21 * s,
                        mx, my],
                width=1.0 * s))
            self._cursor_group.add(Color(0.15, 0.85, 1.0, 0.35))
            self._cursor_group.add(Line(
                points=[mx, my, mx + 18 * s, my - 4 * s,
                        mx + 11 * s, my - 9 * s, mx + 13 * s, my - 21 * s,
                        mx, my],
                width=2.5 * s))
            self.canvas.after.add(self._cursor_group)
        else:
            if self._cursor_group is not None:
                self.canvas.after.remove(self._cursor_group)
                self._cursor_group = None

        # --- РїСЂРѕРіСЂРµСЃСЃ-С‚СЂРµРєР°: С‚РѕРЅРєР°СЏ РЅРµРѕРЅРѕРІР°СЏ РїРѕР»РѕСЃРєР° РїРѕ РЅРёР¶РЅРµРјСѓ РєСЂР°СЋ СЌРєСЂР°РЅР° ---
        # РїРµСЂРµСЃС‡РёС‚С‹РІР°РµС‚СЃСЏ РєР°Р¶РґС‹Р№ РєР°РґСЂ; РїСЂРёРІСЏР·Р°РЅР° СЃС‚СЂРѕРіРѕ Рє self.x/self.y/self.width
        h_bar = max(2.0, _sc(3.5))
        if (self.active
                and self.state in ('ready', 'playing', 'paused')
                and float(getattr(self, 'track_duration', 0.0) or 0.0) > 0.0):
            dur = float(self.track_duration)
            if self.state == 'ready':
                ratio = 0.0
            else:
                now = float(getattr(self, 'game_time', 0.0))
                ratio = max(0.0, min(1.0, now / dur))
            self._pb_ratio = ratio
            self._pb_bg.pos = (self.x, self.height - h_bar)
            self._pb_bg.size = (self.width, h_bar)
            self._pb_fg.pos = (self.x, self.height - h_bar)
            self._pb_fg.size = (self.width * ratio, h_bar)
        else:
            self._pb_bg.pos = (self.x, self.height - h_bar)
            self._pb_bg.size = (0.0, 0.0)
            self._pb_fg.pos = (self.x, self.height - h_bar)
            self._pb_fg.size = (0.0, 0.0)

        # --- С„РѕРЅ РіРёРїРµСЂСЃРєРѕСЂРѕСЃС‚Рё: РІРёРґРµРЅ РІ ready/playing/paused, СЃРєСЂС‹С‚ РёРЅР°С‡Рµ -----
        if hasattr(self, '_hyperspace'):
            if self.active and self.state in ('ready', 'playing', 'paused'):
                self._hyperspace.opacity = 1.0
                if self.state == 'ready':
                    self._hyperspace.update_state(0.0, 0.0)
                else:
                    now = float(getattr(self, 'game_time', 0.0))
                    dur = float(getattr(self, 'track_duration', 0.0) or 0.0)
                    ratio = max(0.0, min(1.0, now / dur)) if dur > 0 else 0.0
                    self._hyperspace.update_state(now, ratio)
            elif self.state == 'finishing':
                # РџР»Р°РІРЅРѕРµ Р·Р°С‚СѓС…Р°РЅРёРµ СѓРїСЂР°РІР»СЏРµС‚СЃСЏ С‡РµСЂРµР· Animation РІ
                # _start_finish_sequence. РџРѕРєР° opacity > 0, Р»СѓС‡Рё РїСЂРѕРґРѕР»Р¶Р°СЋС‚ Р»РµС‚РµС‚СЊ.
                if self._hyperspace.opacity > 0.001:
                    now = float(getattr(self, 'game_time', 0.0))
                    self._hyperspace.update_state(now, 1.0)
            else:
                self._hyperspace.opacity = 0.0

        # РЁР›РђР“Р‘РђРЈРњ РџРђРЈР—Р«: РїРѕРєР° РІРёСЃРёС‚ РјРµРЅСЋ РїР°СѓР·С‹ -- РќРРљРђРљРћР™ РіРµР№РјРїР»РµР№РЅРѕР№ Р»РѕРіРёРєРё.
        # fx.update РЅРµ Р·РѕРІС‘С‚СЃСЏ -> СЃС„РµСЂС‹, РѕСЃРєРѕР»РєРё Рё СЃР»РµРґС‹ Р·Р°СЃС‚С‹РІР°СЋС‚ РІ РїСЂРѕСЃС‚СЂР°РЅСЃС‚РІРµ;
        # Р±Р°СЂ INCREDIBLE РЅРµ СѓР±С‹РІР°РµС‚; СЃРїР°РІРЅ/РїРѕРґС€Р°РіРё СЂРµР·Р° РЅРµ СЃС‡РёС‚Р°СЋС‚СЃСЏ. РњРёСЂ Р·Р°РјРёСЂР°РµС‚.
        if self.state == 'paused':
            return

        # --- Р¤РРќРРЁ: С‡С‘СЂРЅР°СЏ РґС‹СЂР° + С‚Р°Р±Р»РёС†Р° СЃС‡С‘С‚Р°, С‚Р°Р№РјРµСЂ С‚РёРєР°РµС‚ РєР°Р¶РґС‹Р№ РєР°РґСЂ ---
        if self.state == 'finishing':
            self._finish_t += dt
            if self._finish_effect is not None:
                self._finish_effect.canvas['u_effect_timer'] = float(self._finish_t)
                self._finish_effect.canvas.ask_update()
            if self._finish_t >= 7.0 and not getattr(self, '_finish_bh_layer_played', False):
                self._finish_bh_layer_played = True
                _sdir = os.path.dirname(os.path.abspath(__file__))
                _p = os.path.join(_sdir, 'sfx', 'BlackHole.mp3')
                if platform != 'android':
                    from audio_engine import play_sfx_pc
                    play_sfx_pc(_p, getattr(self, 'volume', 1.0))
                else:
                    from kivy.core.audio import SoundLoader
                    _snd = SoundLoader.load(_p)
                    if _snd is not None:
                        _snd.volume = getattr(self, 'volume', 1.0)
                        _snd.play()
            if self._finish_t >= 14.0:
                self._complete_finish_sequence()

        self.fx.update(dt)

        # --- INCREDIBLE: Р±Р°СЂ СѓС‚РµРєР°РµС‚, РїРѕРєР° РёРґС‘С‚ СѓСЃРёР»РµРЅРЅС‹Р№ СЂРµР¶РёРј --------------
        if self._buff_t > 0.0:
            self._buff_t = max(0.0, self._buff_t - dt)
            if self._buff_t <= 0.0:
                self._bar = 0.0
                self._bar_w.set_value(0.0, color=PERFECT_RGB)
                print('[INCREDIBLE] СЂРµР¶РёРј Р·Р°РєРѕРЅС‡РёР»СЃСЏ, Р±Р°СЂ РїСѓСЃС‚')
            else:
                self._bar = PERFECT_BAR_N * (self._buff_t / INCREDIBLE_T)
                self._bar_w.set_value(self._bar, color=INCREDIBLE_RGB)

        if self.state == 'effects' or self._in_scale_mode:
            self._fx_clock += dt        # РїСЂРµРІСЊСЋ: С‡Р°СЃС‹ РёРґСѓС‚ Р±РµР· РјСѓР·С‹РєРё
            # Р’РРўР РРќРђ: С‚СЂРё РґРµРјРѕ-С„РёРіСѓСЂС‹ СЃС‚СЂРѕРіРѕ РІРµСЂС‚РёРєР°Р»СЊРЅС‹Рј СЂСЏРґРѕРј РЅР°РїСЂРѕС‚РёРІ
            # СЃРІРѕРёС… С‡РµРєР±РѕРєСЃРѕРІ. РђРєС‚РёРІРЅР°СЏ (С‚РёРї СЃРѕРІРїР°РґР°РµС‚ СЃ Р°РєС‚РёРІРЅС‹Рј С‡РµРєР±РѕРєСЃРѕРј
            # РјРµРЅСЋ) вЂ” СЏСЂРєР°СЏ (fade = 1.0), РєСЂСѓС‚РёС‚СЃСЏ Рё СЂР°Р·СЂРµР·Р°РµС‚СЃСЏ СЂР°Р· РІ 3 СЃ.
            # РћСЃС‚Р°Р»СЊРЅС‹Рµ РіР°СЃСЏС‚СЃСЏ (fade = 0.0) вЂ” РјСѓСЃРѕСЂРЅС‹С… РїРёРєСЃРµР»РµР№ РІ СѓРіР»Сѓ
            # (0, 0) РЅРµ СЃРѕР·РґР°СЋС‚, С‚.Рє. РєР°Р¶РґР°СЏ РїСЂРёР±РёС‚Р° Рє СЃРІРѕРµР№ СЃС‚СЂРѕРєРµ.
            stars = []
            active_kind = self._fx_kind if self._fx_kind in ('star', 'cube', 'water', 'neutron') else 'star'
            # Р”РёРЅР°РјРёС‡РµСЃРєРё РѕР±РЅРѕРІР»СЏРµРј "РїРёРЅ" РїРѕР·РёС†РёР№: РїСЂРё РїРµСЂРІРѕРј СЃС‚Р°СЂС‚Рµ РѕРєРЅРѕ РµС‰С‘
            # РјРѕРіР»Рѕ РЅРµ РёРјРµС‚СЊ СЂРµР°Р»СЊРЅРѕРіРѕ СЂР°Р·РјРµСЂР°, Рё С„РёРіСѓСЂС‹ РјРѕРіР»Рё РѕСЃС‚Р°С‚СЊСЃСЏ РІ (0,0).
            # РљР°Рє С‚РѕР»СЊРєРѕ Kivy Р·Р°РґР°СЃС‚ self.width/self.height вЂ” С„РёРіСѓСЂС‹ РјРіРЅРѕРІРµРЅРЅРѕ
            # РІСЃС‚Р°РЅСѓС‚ РЅР° СЃРІРѕРё СЃС‚СЂРѕРєРё РЅР°РїСЂРѕС‚РёРІ С‡РµРєР±РѕРєСЃРѕРІ.
            for k, demo_shape in self._demos.items():
                idx = 0 if k == 'star' else (1 if k == 'cube' else 2)
                current_px = self.width * 0.75
                current_py = self.height / 2 + 96 - idx * 56
                if self._in_scale_mode and k == 'star':
                    # Р­РєСЂР°РЅ РјР°СЃС€С‚Р°Р±Р°: Р·РІРµР·РґР° СЃРїСЂР°РІР° (0.72, 0.48), СЂР°РґРёСѓСЃ
                    # СЃР»РµРґСѓРµС‚ Р·Р° РєРЅРѕРїРєР°РјРё -10% / +10% / РЎР±СЂРѕСЃ.
                    current_px = self.width * 0.72
                    current_py = self.height * 0.52
                    demo_shape._scale_mult = self.user_scale_mult
                demo_shape.pin = (current_px, current_py)
            for kind, s in self._demos.items():
                s.update_pos(self._fx_clock)          # pin: РїРѕР·РёС†РёСЏ С„РёРєСЃРёСЂРѕРІР°РЅР°
                st = list(s.star_state(self._fx_clock))
                st[4] = 1.0 if kind == active_kind else 0.0   # fade
                stars.append(tuple(st))
            self.fx.set_stars(stars)
            # РґРµРјРѕРЅСЃС‚СЂР°С†РёРѕРЅРЅС‹Р№ СЂР°Р·СЂРµР· Р°РєС‚РёРІРЅРѕР№ С„РёРіСѓСЂС‹ СЂР°Р· РІ 3 СЃРµРєСѓРЅРґС‹
            now = self._fx_clock
            last = getattr(self, '_fx_last_slice', 0.0)
            if active_kind in self._demos and now - last >= 3.0:
                s = self._demos[active_kind]
                r = s.radius_at(now)
                self.fx.emit_slice(s.x, s.y, color=s.rgb, radius=r)
                self._fx_last_slice = now
            self._update_hud()
            return
        elif self.state != 'playing':
            self._last_mouse = None     # СЃРІР°Р№Рї С‡РµСЂРµР· РїР°СѓР·Сѓ РЅРµ СЂРµР¶РµС‚ РЅРѕС‚С‹
            self._touches.clear()       # РјСѓР»СЊС‚РёС‚Р°С‡: СЃР±СЂРѕСЃРёС‚СЊ РІСЃРµ РїР°Р»СЊС†С‹
            self._cur_now = None        # РїСѓС‚СЊ СЃС„РµСЂС‹ С‡РµСЂРµР· РїР°СѓР·Сѓ РЅРµ С‚СЏРЅРµРј
            self._update_hud()
            return

        # --- РџР Р•Р”РћРҐР РђРќРРўР•Р›Р¬: РЅРµ РѕР±РЅРѕРІР»СЏРµРј РёРіСЂРѕРІРѕР№ С†РёРєР» Р±РµР· РІР°Р»РёРґРЅРѕР№ СЃРµС‚РєРё ---
        if self.state != 'playing' or not getattr(self, 'tick_duration', 0):
            return True

        self.game_time = self._paused_pos + (time.perf_counter() - self.start_timestamp)
        now = self.game_time
        current_game_tick = self.game_time / self.tick_duration
        prev_now = self._cur_now        # РІСЂРµРјСЏ РїСЂРѕС€Р»РѕРіРѕ РєР°РґСЂР°
        self._cur_now = now

        # --- Р–РЃРЎРўРљРђРЇ РЎРРќРҐР РћРќРР—РђР¦РРЇ РђРЈР”РРћ СЃ pause_time РїРѕСЃР»Рµ СЂРµР·СЋРјР° ----------
        # РРіСЂРѕРІРѕР№ С‚Р°Р№РјРµСЂ (now) -- РёСЃС‚РѕС‡РЅРёРє РёСЃС‚РёРЅС‹. Р•СЃР»Рё РґСЂР°Р№РІРµСЂ РјРѕС‚Р°РµС‚ С‚СЂРµРє
        # (get_pos Р¶РёРІРѕР№, mp3/ogg) Рё Р°СѓРґРёРѕ СЂР°Р·РѕС€Р»РѕСЃСЊ СЃ С‚Р°Р№РјРµСЂРѕРј Р±РѕР»СЊС€Рµ С‡РµРј
        # РЅР° 2 СЃ (seek РЅРµ РїСЂРёРєР»РµРёР»СЃСЏ / РѕС‚СЃС‚Р°Р») -- РґРѕРІРѕСЂР°С‡РёРІР°РµРј РЅР° С‚РµРєСѓС‰СѓСЋ
        # РёРіСЂРѕРІСѓСЋ СЃРµРєСѓРЅРґСѓ. Р”СЂР°Р№РІРµСЂС‹ СЃ get_pos==0 РјРѕР»С‡Р° РїСЂРѕРїСѓСЃРєР°РµРј.
        if self._resume_sync_t > 0.0:
            self._resume_sync_t = max(0.0, self._resume_sync_t - dt)
            if self._sound is not None:
                try:
                    gp = float(self._sound.get_pos())
                except Exception:                   # noqa: BLE001
                    gp = 0.0
                if gp > 0.0 and abs(gp - now) > 2.0:
                    try:
                        self._sound.seek(now)
                        print('[PAUSE] update-СЃРёРЅС…СЂ: get_pos=%0.1f -> '
                              'seek(%0.1f)' % (gp, now))
                    except Exception:               # noqa: BLE001
                        pass

        # --- СЃРµРіРјРµРЅС‚С‹ Р»РµР·РІРёСЏ РґР»СЏ СЌС‚РѕРіРѕ РєР°РґСЂР° (РїР°Р»СЊС†С‹ РЅР° Android / РјС‹С€СЊ РЅР° РџРљ) ---
        blade_segs = []  # СЃРїРёСЃРѕРє (prev, curr) РґР»СЏ РїРѕРґС€Р°РіРѕРІ 200 Р“С†
        hold_pts = []  # РЅРµРїРѕРґРІРёР¶РЅС‹Рµ С‚РѕС‡РєРё РїР»Р°Р·РјРµРЅРЅРѕРіРѕ СЂРµР·Р°РєР° (РїР°Р»РµС†/РєСѓСЂСЃРѕСЂ Р·Р°Р¶Р°С‚ РЅР° РјРµСЃС‚Рµ)
        if platform == 'android':
            # РњСѓР»СЊС‚РёС‚Р°С‡: СЂР°Р·РґРµР»С‘РЅРЅС‹Р№ С‚СЂРµРєРёРЅРі РїР°Р»СЊС†РµРІ (Р±РµР· Window.mouse_pos / _last_mouse)
            for uid, td in list(self._touches.items()):
                prev = td['prev']
                curr = td['curr']
                if prev != curr:
                    # СЃР»РµРґ Р»РµР·РІРёСЏ РїР°Р»СЊС†Р° вЂ” РѕРґРёРЅ СЂР°Р· Р·Р° РєР°РґСЂ
                    self.fx.add_trail(prev[0], prev[1], curr[0], curr[1],
                                      life=TRAIL_LIFE,
                                      orange_stream=(self._stream_active and self._buff_t <= 0.0),
                                      tip=self._trail_tip())
                    blade_segs.append((prev, curr))
                    td['prev'] = curr  # Р·Р°С‰С‘Р»РєРЅСѓС‚СЊ prev РґР»СЏ СЃР»РµРґСѓСЋС‰РµРіРѕ РєР°РґСЂР°
                else:
                    # РїР°Р»РµС† Р·Р°Р¶Р°С‚ РЅР° РјРµСЃС‚Рµ вЂ” РїР»Р°Р·РјРµРЅРЅР°СЏ РґСѓРіР° + Р±РµРЅРіР°Р»СЊСЃРєРёРµ РёСЃРєСЂС‹
                    # (Р±РµР· СЃРґРІРёРіР° СЃР»РµРґР°; СЂРµР¶РµРј РІ С†РёРєР»Рµ РїРѕРґС€Р°РіРѕРІ 200 Р“С† С‡РµСЂРµР· hold_pts)
                    px, py = float(curr[0]), float(curr[1])
                    hold_pts.append((px, py))
                    # РІРЅРµС€РЅРёР№ СЌР»РµРєС‚СЂРёС‡РµСЃРєРёР№ С†РёР°РЅРѕРІС‹Р№ РѕСЂРµРѕР» (SHAPE_DROP)
                    self.fx._spawn(1, px, py, speed=(0.0, 0.0),
                                   life=(0.05, 0.08),
                                   size=(_sc(14.0), _sc(14.0)),
                                   color=(0.15, 0.75, 1.0), strength=0.9,
                                   shape=2.0, follow_vel=0)
                    # СЏСЂРєР°СЏ РїР»Р°Р·РјРµРЅРЅР°СЏ Р·РІРµР·РґР°-РІСЃРїС‹С€РєР° РІ С†РµРЅС‚СЂРµ (SHAPE_FLASH)
                    self.fx._spawn(1, px, py, speed=(0.0, 0.0),
                                   life=(0.04, 0.07),
                                   size=(_sc(9.0), _sc(9.0)),
                                   color=(0.85, 0.97, 1.0), strength=1.4,
                                   shape=3.0, follow_vel=0)
                    # РєРѕСЂРѕС‚РєРёРµ РјРёРєСЂРѕ-РёСЃРєСЂС‹ Р±РµРЅРіР°Р»СЊСЃРєРѕРіРѕ РѕРіРЅСЏ (SHAPE_SPARK, С‡РёСЃС‚Рѕ РІРёР·СѓР°Р»СЊРЅРѕ, weld=False)
                    self.fx._spawn(3, px, py, speed=(_sc(140.0), _sc(340.0)),
                                   spread=2.0 * math.pi,
                                   life=(0.06, 0.13),
                                   size=(_sc(1.8), _sc(3.0)),
                                   elong=(3.0, 5.0),
                                   color=(0.75, 0.93, 1.0), strength=1.5,
                                   damp=(0.85, 0.92), shape=0.0, follow_vel=1,
                                   weld=False)
        else:
            # РџРљ: РІРѕР¶РґРµРЅРёРµ РєСѓСЂСЃРѕСЂРѕРј С‡РµСЂРµР· Window.mouse_pos / self._last_mouse
            try:
                mouse_b = (float(Window.mouse_pos[0]), float(Window.mouse_pos[1]))
            except Exception:  # noqa: BLE001 -- РѕРєРЅРѕ Р±РµР· РјС‹С€Рё
                mouse_b = None
            mouse_a = self._last_mouse  # РїРѕР·РёС†РёСЏ РјС‹С€Рё РїСЂРѕС€Р»РѕРіРѕ РєР°РґСЂР°
            self._last_mouse = mouse_b
            if (mouse_a is not None and mouse_b is not None
                    and mouse_a != mouse_b):
                # СЃР»РµРґ РјС‹С€Рё вЂ” РѕРґРёРЅ СЂР°Р· Р·Р° РєР°РґСЂ
                self.fx.add_trail(mouse_a[0], mouse_a[1],
                                  mouse_b[0], mouse_b[1], life=TRAIL_LIFE,
                                  orange_stream=(self._stream_active and self._buff_t <= 0.0),
                                  tip=self._trail_tip())
                blade_segs.append((mouse_a, mouse_b))
            # РџР»Р°Р·РјРµРЅРЅС‹Р№ С„Р°РєРµР» РЅР° РџРљ вЂ” РіРѕСЂРёС‚ РІСЃРµРіРґР° РїРѕРґ РєРѕРЅС‡РёРєРѕРј РєСѓСЂСЃРѕСЂР°
            if mouse_b is not None:
                px, py = float(mouse_b[0]), float(mouse_b[1])
                hold_pts.append((px, py))
                # РІРЅРµС€РЅРёР№ СЌР»РµРєС‚СЂРёС‡РµСЃРєРёР№ С†РёР°РЅРѕРІС‹Р№ РѕСЂРµРѕР» (SHAPE_DROP)
                self.fx._spawn(1, px, py, speed=(0.0, 0.0),
                               life=(0.05, 0.08),
                               size=(_sc(14.0), _sc(14.0)),
                               color=(0.15, 0.75, 1.0), strength=0.9,
                               shape=2.0, follow_vel=0)
                # СЏСЂРєР°СЏ РїР»Р°Р·РјРµРЅРЅР°СЏ Р·РІРµР·РґР°-РІСЃРїС‹С€РєР° РІ С†РµРЅС‚СЂРµ (SHAPE_FLASH)
                self.fx._spawn(1, px, py, speed=(0.0, 0.0),
                               life=(0.04, 0.07),
                               size=(_sc(9.0), _sc(9.0)),
                               color=(0.85, 0.97, 1.0), strength=1.4,
                               shape=3.0, follow_vel=0)
                # РєРѕСЂРѕС‚РєРёРµ РјРёРєСЂРѕ-РёСЃРєСЂС‹ Р±РµРЅРіР°Р»СЊСЃРєРѕРіРѕ РѕРіРЅСЏ (SHAPE_SPARK, С‡РёСЃС‚Рѕ РІРёР·СѓР°Р»СЊРЅРѕ, weld=False)
                self.fx._spawn(3, px, py, speed=(_sc(140.0), _sc(340.0)),
                               spread=2.0 * math.pi,
                               life=(0.06, 0.13),
                               size=(_sc(1.8), _sc(3.0)),
                               elong=(3.0, 5.0),
                               color=(0.75, 0.93, 1.0), strength=1.5,
                               damp=(0.85, 0.92), shape=0.0, follow_vel=1,
                               weld=False)

        # Проверка гибели при потере щита (hp <= 0)
        if self.hp <= 0.0:
            self._stop_sound()
            # Звук смерти от потери щита
            _ldir = os.path.dirname(os.path.abspath(__file__))
            _lpaths = [os.path.join(_ldir, 'lose.mp3'), os.path.join(_ldir, 'sfx', 'lose.mp3')]
            _lsnd = None
            for _p in _lpaths:
                if os.path.exists(_p):
                    if platform != 'android':
                        from audio_engine import play_sfx_pc
                        play_sfx_pc(_p, getattr(self, 'volume', 1.0))
                        break
                    from kivy.core.audio import SoundLoader
                    _lsnd = SoundLoader.load(_p)
                    if _lsnd is not None:
                        break
            if _lsnd is not None:
                if getattr(_lsnd, 'state', '') == 'play':
                    _lsnd.stop()
                _lsnd.volume = getattr(self, 'volume', 1.0)
                _lsnd.play()
            self.state = 'collapsing'
            # Яркая красная вспышка на весь экран
            self.fx._spawn(1, self.width / 2, self.height / 2,
                           life=(0.15, 0.25),
                           size=(_sc(70.0), _sc(110.0)),
                           color=(1.0, 0.12, 0.12), strength=2.0, shape=SHAPE_FLASH)
            # Разбить все активные сферы на красные осколки (без очков)
            for _other in list(self._active):
                _ocol = (1.0, 0.12, 0.12)
                _orad = getattr(_other, 'radius', _sc(10.0))
                self.fx.emit_slice(_other.x, _other.y, color=_ocol, power=1.0, radius=_orad)
                self.fx.slice_halves(_other.x, _other.y, radius=_orad,
                                     color=_ocol, angle=CUT_ANGLE, power=1.0)
                if _other in self._active:
                    self._active.remove(_other)
                self._remove(_other)
            # Через 0.5 с — меню поражения / автоповтор
            Clock.schedule_once(lambda dt: self._death_delayed(), 0.5)

        # --- РџРћР”РЁРђР“Р 200 Р“С†: СЂРµР· РїСЂРѕРІРµСЂСЏРµС‚СЃСЏ РЅРµ СЂР°Р· Р·Р° РєР°РґСЂ, Р° РєР°Р¶РґС‹Рµ ~5 РјСЃ ---
        # Kivy Р·РѕРІС‘С‚ update() СЂР°Р· Р·Р° РєР°РґСЂ (60 Р“С†), РїРѕСЌС‚РѕРјСѓ РґСЂРѕР±РёРј РёРЅС‚РµСЂРІР°Р»
        # РєР°РґСЂР°: РїРѕР·РёС†РёРё СЃС„РµСЂ Р±РµСЂСѓС‚СЃСЏ РёР· С‚РѕС‡РЅРѕР№ С„РѕСЂРјСѓР»С‹ pos_at(t), Р»РµР·РІРёРµ
        # РёРЅС‚РµСЂРїРѕР»РёСЂСѓРµС‚СЃСЏ РїРѕ С‚РѕРјСѓ Р¶Рµ РІСЂРµРјРµРЅРё. Р Р°Р·СЂРµС€РµРЅРёРµ РјРѕРјРµРЅС‚Р° СЂРµР·Р°
        # 1/200 СЃ РІРјРµСЃС‚Рѕ 1/60, Рё СѓРґР°СЂ РїСЂРёС…РѕРґРёС‚СЃСЏ СЂРѕРІРЅРѕ РЅР° СЃРІРѕР№ СЃСѓР±-С‚РёРє.
        span = (now - prev_now) if (prev_now is not None
                                    and prev_now <= now) else 0.0
        steps = max(1, min(SUB_MAX, int(span * SUB_HZ) + 1))
        for i in range(1, steps + 1):
            k0 = (i - 1) / float(steps)
            k1 = i / float(steps)
            t0 = prev_now + span * k0 if span else now
            t1 = prev_now + span * k1 if span else now
            self._spawn_due(t1)              # РІС‹С‡РёСЃР»СЏРµС‚ self.ahead_ticks
            # РўРРљ-Р‘РђР—РРЎРќР«Р™ РЎРџРђР’Рќ: РЅРѕС‚Р° СЂРѕР¶РґР°РµС‚СЃСЏ РєРѕРіРґР° hit_tick - ahead_ticks <= current_tick
            if self.state != 'playing':
                continue  # коллапс/конец игры — спавн новых нот остановлен
            stream_active = self._stream_spawner.update(t1, self.width, self.height, self.map_name,
                                                        self.track_title, self._spawn_stream_sphere,
                                                        beat_notes=getattr(self, 'level_notes', None),
                                                        tick_duration=getattr(self, 'tick_duration', None))
            self._stream_active = stream_active
            while (self.note_pointer < len(self.level_notes)
                   and (self.level_notes[self.note_pointer]["tick"] - self.ahead_ticks) <= current_game_tick):
                note_data = self.level_notes[self.note_pointer]
                self.note_pointer += 1
                self._idx = self.note_pointer  # СЃРёРЅС…СЂРѕРЅРёР·РёСЂСѓРµРј СЃРѕ СЃС‚Р°СЂС‹Рј СѓРєР°Р·Р°С‚РµР»РµРј РґР»СЏ _spawn_one
                if stream_active:
                    continue                       # Потоковые ряды — обычные ноты не спавним
                if random.random() > self._density(self._progress(note_data['t'])):
                    continue                       # СЂР°Р·РіРѕРЅ: РІ РЅР°С‡Р°Р»Рµ С€Р°СЂРѕРІ РјРµРЅСЊС€Рµ
                exact_hit_time = note_data["tick"] * self.tick_duration
                note = {'t': exact_hit_time, 'kind': note_data.get('kind', 'onset')}
                self._spawn_one(note)
            for s in self._active:
                s.update_pos(t1)             # С‚РѕС‡РЅР°СЏ РїРѕР·РёС†РёСЏ РЅР° СЃСѓР±-С‚РёРєРµ
            # Р›РµР·РІРёРµ РєР°Р¶РґРѕРіРѕ Р°РєС‚РёРІРЅРѕРіРѕ СЃРµРіРјРµРЅС‚Р° (РїР°Р»РµС† / РјС‹С€СЊ)
            for (pa, pb) in blade_segs:
                pa_s = (pa[0] + (pb[0] - pa[0]) * k0,
                        pa[1] + (pb[1] - pa[1]) * k0)
                pb_s = (pa[0] + (pb[0] - pa[0]) * k1,
                        pa[1] + (pb[1] - pa[1]) * k1)
                self._blade_sweep(pb_s[0], pb_s[1], t1, t0, prev=pa_s)

            # РњРіРЅРѕРІРµРЅРЅС‹Р№ СЂРµР· РІ С‚РѕС‡РєР°С…, РіРґРµ РїР°Р»РµС† (Android) / РєСѓСЂСЃРѕСЂ (РџРљ)
            # Р·Р°Р¶Р°С‚ РЅР° РјРµСЃС‚Рµ: РїСЂРѕРІРµСЂСЏРµРј РєР°Р¶РґСѓСЋ Р°РєС‚РёРІРЅСѓСЋ СЃС„РµСЂСѓ РЅР° РєР°Р¶РґРѕРј
            # СЃСѓР±-С‚РёРєРµ 200 Р“С†, Р±РµР· РѕР¶РёРґР°РЅРёСЏ СЃР»РµРґСѓСЋС‰РµРіРѕ РєР°РґСЂР°.
            for (hx, hy) in hold_pts:
                for s in list(self._active):
                    if (s.sliceable(t1)
                            and math.hypot(s.x - hx, s.y - hy)
                            <= s.radius_at(t1) + SWIPE_TOL):
                        self._slice(s, t1)

        # <СЃРІР°СЂРєР°> INCREDIBLE: РёСЃРєСЂС‹ РЅР° РєРѕРЅС†Рµ СЃР»РµРґР° СЂРµР¶СѓС‚ РІСЃС‘, С‡РµРіРѕ РєРѕСЃРЅСѓС‚СЃСЏ
        self._spark_cuts(now)

        # РїРѕР»С‘С‚ Genesis-Р·РІРµР·Рґ; СЂР°Р·СЂРµР·Р°РЅРЅС‹Рµ СЂР°СЃС‚РІРѕСЂСЏСЋС‚СЃСЏ (РјРѕСЃС‚ Рє РїРѕР»РѕРІРёРЅРєР°Рј),
        # РЅРµСЃСЂРµР·Р°РЅРЅС‹Рµ С‚РёС…Рѕ РїР°РґР°СЋС‚ Р·Р° СЌРєСЂР°РЅ
        stars = []
        for s in list(self._active):
            if s.dead:
                if s.die_done(now):            # РїРѕРіР°СЃР»Р° -- СѓР±РёСЂР°РµРј
                    if s in self._active:
                        self._active.remove(s)
                    self._remove(s)
                else:
                    stars.append(s.star_state(now))   # нейтронная звезда — через общий шейдерный список stars
                continue
            if s.should_remove(now):
                if s in self._active:
                    self._active.remove(s)
                self._remove(s)
                if getattr(s, 'is_neutron', False):
                    # Нейтронная звезда улетела за экран — просто удаляем:
                    # без потери ХП, без увеличения _nmiss и без сброса комбо.
                    continue
                self._nmiss += 1
                self.hp = max(0.0, self.hp - 20.0)
                self._update_hp_bar()
                if self.hp <= 0.0 and self.state == 'playing':
                    Clock.schedule_once(lambda dt: self._death_delayed(), 0.5)
                if self.state != 'playing':
                    break
                # СЃРµСЂРёСЏ РїРѕРїР°РґР°РЅРёР№ РѕР±РѕСЂРІР°Р»Р°СЃСЊ -> РїСЂРѕСЃС‚Рѕ СЃР±СЂРѕСЃ СЃС‡С‘С‚С‡РёРєР°
                self._break_streak()
                print('[MISS] СЃС„РµСЂР° СѓС€Р»Р° РЅРµСЃСЂРµР·Р°РЅРЅРѕР№: dt=%+.0f РјСЃ'
                      % ((now - s.hit_time) * 1000.0))
            else:
                stars.append(s.star_state(now))   # нейтронная звезда — через общий шейдерный список stars
        self.fx.set_stars(stars)

        # РєРѕРЅРµС† С‚СЂРµРєР°: РјСѓР·С‹РєР° РґРѕРёРіСЂР°Р»Р° -> Р¤РРќРђР›Р¬РќР«Р™ РЎР§РЃРў
        duration = float(getattr(self, 'track_duration', 0.0) or 0.0)
        duration = TRACK_DURATION_OVERRIDE.get(self.map_name, duration)
        # РќР°РґС‘Р¶РЅС‹Р№ С„РёРЅРёС€ С‚РѕР»СЊРєРѕ РїРѕ РёРіСЂРѕРІРѕРјСѓ С‚Р°Р№РјРµСЂСѓ (+ Р·Р°РїР°СЃ 1.0 СЃ) Рё РїРѕСЃР»Рµ
        # С‚РѕРіРѕ, РєР°Рє РІСЃРµ РЅРѕС‚С‹ РєР°СЂС‚С‹ РїРѕСЏРІРёР»РёСЃСЊ Рё СѓС€Р»Рё СЃ СЌРєСЂР°РЅР°. РќР° Android
        # Р·РІСѓРєРѕРІРѕР№ РїР»РµРµСЂ РјРѕР¶РµС‚ РєСЂР°С‚РєРѕРІСЂРµРјРµРЅРЅРѕ РѕС‚РґР°РІР°С‚СЊ state=='stop' /
        # РЅРµС‚РѕС‡РЅС‹Р№ get_pos() Р·Р°РґРѕР»РіРѕ РґРѕ СЂРµР°Р»СЊРЅРѕРіРѕ РєРѕРЅС†Р° РїРµСЃРЅРё вЂ” РЅРµ РґРѕРІРµСЂСЏРµРј
        # РѕРґРЅРѕРјСѓ С‚РѕР»СЊРєРѕ С„Р»Р°РіР°Рј Р°СѓРґРёРѕ.
        if self.state == 'playing' and duration > 0:
            all_notes_spawned = self.note_pointer >= len(self.level_notes)
            screen_clear = not self._active
            if now >= max(0.0, duration - 10.0):
                if self._finish_effect is None:
                    self._finish_effect = FinishBlackHoleEffect(
                        size=Window.size, pos=(0, 0))
                    self.add_widget(self._finish_effect,
                                    index=max(0, len(self.children) - 1))
                _pre_t = max(0.0, min(10.0, now - max(0.0, duration - 10.0)))
                self._finish_effect._timer = _pre_t
                self._finish_effect.canvas['u_effect_timer'] = float(_pre_t)
                self._finish_effect.canvas.ask_update()
                if hasattr(self, '_hyperspace') and self._hyperspace.canvas is not None:
                    self._hyperspace.canvas['u_swirl'] = float(_pre_t / 10.0)
            if all_notes_spawned and screen_clear and now >= duration:
                self._record_run_stats(completed=True)
                self._start_finish_sequence()

        if self.state == 'effects':
            self._effects_autoslice(now)     # РїСЂРµРІСЊСЋ: С„РёРіСѓСЂС‹ С‚Р°СЋС‚ СЃР°РјРё

        self._update_hud()
        self._stream_spawner.draw_rings(self.canvas, now)

from app import RhythmSlasherApp


if __name__ == '__main__':
    try:
        RhythmSlasherApp().run()
    except Exception as e:
        import traceback
        traceback.print_exc()
        input("Press Enter to exit...")
