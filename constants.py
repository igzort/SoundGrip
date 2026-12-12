# -*- coding: utf-8 -*-
"""soundgrip.constants — общие игровые константы и вспомогательная функция _sc."""

import math
import os

from kivy.core.window import Window
from kivy.utils import platform


def _sc(v):
    base = max(1.0, Window.height / 720.0)
    if platform == 'android':
        base *= 1.5
    return v * base


# --- флаг разработки -----------------------------------------------------------
# True — показать кнопку переключения режимов ПК/Android в настройках для тестов.
DEV_MODE = False


# --- базовые пути и аудио -----------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MAPS_DIR = os.path.join(BASE_DIR, 'beatmaps')
SONGS = {
    'chaoz_fantasy': 'Chaoz Fantasy.mp3',
    'backinblack': '_bb.wav',
    'sparkler': 'Sparkler.mp3',
    'blue_marine': 'blue-marine.mp3',
    'red_13': 'Red_13.mp3',
    'ephixa_diablo_dub_diablo_s_tristram_theme_remix': 'Ephixa \u2014 Diablo Dub (Diablo\u2019s Tristram Theme Remix) (www.lightaudio.ru).mp3'
}
MENU_TRACK = 'paragonx9-deflection_mini.mp3'
MENU_MUSIC_PATH = os.path.join(BASE_DIR, MENU_TRACK)
TRACK_DURATION_OVERRIDE = {
    'ephixa_diablo_dub_diablo_s_tristram_theme_remix': 206.5,
}
DEFAULT_AUDIO_OFFSET = 0.05

# --- броски фруктов (Fruit Ninja-стиль) --------------------------------------
TOSS_G = _sc(1500.0)
TOSS_G_DOWN = _sc(375.0)
TOSS_PEAK = 0.56
TOSS_PEAK_JITTER = _sc(45.0)
TOSS_LAUNCH_Y = _sc(-90.0)
TOSS_X_MIN = _sc(90.0)
CULL_MARGIN = 100.0
TOSS_SIDE = 0.10
TOSS_TRAVEL = 1.18
SIDE_SPEED_K = 0.85
STAR_DIE_T = 0.0
CUT_ANGLE = math.radians(200.0)
SLICE_EARLY = 0.25

# --- фазы полёта --------------------------------------------------------------
PHASE_SIDE_IN = 0.22
PHASE_SIDE_FULL = 0.50
PHASE_TOP_IN = 0.55
PHASE_TOP_FULL = 0.82

TOP_SPEED_K = 0.5
TOP_G_K = TOP_SPEED_K * TOP_SPEED_K
DENSITY_START = 0.55
DENSITY_FULL_AT = 0.40
TOP_LAUNCH_MARGIN = _sc(110.0)
SPHERE_R = _sc(22.5)
HB_STEP = _sc(5.0)
SUB_HZ = 200.0
SUB_MAX = 8
HIT_WIN_300 = 0.06
HIT_WIN_100 = 0.12
MAX_NOTES = 32
CUBE_EVERY = 5
WATER_EVERY = 3
CUBE_TILT = math.radians(24.0)
CUBE_GRIDS = ((3, 1.0),)

SWIPE_TOL = 0.0
TRAIL_LIFE = (0.2, 0.2)

# --- PERFECT / INCREDIBLE -----------------------------------------------------
PERFECT_AT = 10
PERFECT_TEXT = 'PERFECT!'
PERFECT_TEXT_T = 1.0
PERFECT_RGB = (0.35, 1.00, 0.55)

PERFECT_BAR_N = 5
PERFECT_BAR_W = 0.60
PERFECT_BAR_H = _sc(14.0)
PERFECT_BAR_MARGIN = _sc(26.0)
PERFECT_BAR_GAP = 0.012
INCREDIBLE_TEXT = 'INCREDIBLE!'
INCREDIBLE_T = 10.0
INCREDIBLE_RGB = (1.00, 0.85, 0.15)
INCREDIBLE_K = 1.0

# --- пауза --------------------------------------------------------------------
PAUSE_W = _sc(400.0)
PAUSE_H = _sc(430.0)
PAUSE_BTN_H = _sc(54.0)
PAUSE_BTN_GAP = _sc(16.0)
PAUSE_VOL_STEP = 0.1

# --- счёт ---------------------------------------------------------------------
SCORE_PER_CUT = 10
SCORE_FONT = _sc(35)
SCORE_RGB = (0.0, 0.75, 1.0)
SCORE_MARGIN = _sc(26.0)

# --- фанфары ------------------------------------------------------------------
FANFARE_SHOTS = 6
FANFARE_STEP = 0.17

# --- эффекты демо / авто-срез -------------------------------------------------
FX_DEMO_GAP = 2.2
FX_DEMO_COUNT = 60
FX_AUTO_SLICE = 0.9
FX_COLOR_CYCLE = 12.0

# --- график смены цветов ------------------------------------------------------
COLOR_SCHEDULE = (10.0, 7.0, 7.0, 5.0, 5.0)
COLOR_BOUNDS = []
_b = 0.0
for _d in COLOR_SCHEDULE:
    _b += _d
    COLOR_BOUNDS.append(_b)
COLOR_BOUNDS = tuple(COLOR_BOUNDS)
COLOR_FINAL_T = COLOR_BOUNDS[-1]

COLOR_POOLS = {
    'water': (
        (0.10, 0.75, 0.95), (0.00, 0.90, 0.80), (0.35, 0.45, 1.00),
        (0.65, 0.20, 0.95), (0.05, 0.95, 0.60), (0.00, 0.60, 1.00),
        (0.85, 0.25, 0.90), (0.20, 1.00, 0.55),
        (1.00, 0.85, 0.15), (1.00, 0.55, 0.05), (1.00, 0.10, 0.25),
        (0.95, 0.20, 0.60),
    ),
    'star': (
        (1.00, 0.85, 0.15), (1.00, 0.45, 0.05), (1.00, 0.10, 0.25),
        (1.00, 1.00, 1.00), (1.00, 0.60, 0.00), (0.95, 0.20, 0.60),
        (1.00, 0.75, 0.30), (0.90, 0.05, 0.10),
        (0.20, 0.35, 0.90), (0.15, 0.85, 0.30), (0.60, 0.03, 0.95),
    ),
    'cube': (
        (0.15, 0.85, 0.30), (0.35, 1.00, 0.10), (0.10, 0.95, 0.65),
        (1.00, 0.52, 0.05), (1.00, 0.12, 0.12), (0.95, 0.30, 0.05),
        (0.60, 0.30, 1.00), (0.20, 0.70, 0.20),
        (0.20, 0.35, 0.90), (0.72, 0.90, 1.00), (0.60, 0.03, 0.95),
        (1.00, 0.85, 0.15),
    ),
}

USE_PATTERN_SPAWN = True
STAR_RGB = {
    1.0: (1.00, 0.85, 0.15),
    2.0: (0.20, 0.35, 0.90),
    3.0: (0.60, 0.03, 0.95),
}

FIGURES = {
    'water': (
        (1.00, 1.00, 1.00),
        (0.72, 0.90, 1.00),
        (0.22, 0.42, 0.90),
        (0.24, 0.78, 0.78),
        (0.60, 0.35, 0.95),
        (1.00, 0.85, 0.15),
        (1.00, 0.55, 0.05),
        (1.00, 0.10, 0.25),
        (0.95, 0.20, 0.60),
    ),
    'star': (
        (1.00, 0.85, 0.15),
        (1.00, 1.00, 1.00),
        (1.00, 0.55, 0.05),
        (1.00, 0.20, 0.10),
        (0.60, 0.03, 0.10),
        (0.20, 0.35, 0.90),
        (0.15, 0.85, 0.30),
        (0.60, 0.03, 0.95),
    ),
    'cube': (
        (0.15, 0.85, 0.30),
        (0.30, 1.00, 0.40),
        (1.00, 1.00, 1.00),
        (1.00, 0.52, 0.05),
        (1.00, 0.12, 0.12),
        (0.20, 0.35, 0.90),
        (0.72, 0.90, 1.00),
        (0.60, 0.03, 0.95),
        (1.00, 0.85, 0.15),
    ),
}