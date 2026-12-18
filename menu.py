# -*- coding: utf-8 -*-
"""menu.py — стартовое меню SoundGrip.

Пункты (главное меню): Выбор мелодии / Эффекты / Настройки / Выход.
Режимы: main / tracks / effects / options / sound / offset / scale.
Раздел «Настройки»: «Звук и вибрация», «Задержка звука», «Масштаб» + «Назад».
Управление: мышь (наведение + клик), ↑/↓ — выбор, Enter/Пробел — ок,
Esc — назад (из подменю в главное, из главного — выход).
Меню не играет музыку: только вызывает колбэки приложения
(on_play / on_exit / on_volume / on_effects).
Меню НЕ хранит ссылку на GameWidget — никакого спавна игровых объектов.
"""
from kivy.core.window import Window
from kivy.core.text import Label as CoreLabel
from kivy.graphics import Color, Rectangle, Line, Ellipse, InstructionGroup, Triangle
from kivy.clock import Clock
from kivy.animation import Animation

from kivy.properties import NumericProperty
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.widget import Widget
from kivy.uix.slider import Slider
from track_carousel import TrackCarouselView
from kivy.uix.switch import Switch
from kivy.uix.label import Label
from kivy.app import App
from kivy.utils import platform

import math
import random
import time
import os
import ctypes
import sys
import struct
import tempfile
import wave
from constants import DEV_MODE
from progress_store import apply_display_mode
from effects import MenuSpaceBgEffect

import tracks as tracklib

def _sc(v):
    """Масштабировать размер под высоту окна (эталон ПК = 720.0)."""
    base = max(1.0, Window.height / 720.0)
    if platform == 'android':
        base *= 1.5
    return v * base


_CLICK_SOUND = None  # кэш синтезированного звука щелчка


def _get_click_sound():
    """Сгенерировать один раз и вернуть путь к .wav щелчка (ПК) или SoundLoader-объект (Android).

    25 мс, мягкий синус 950 Гц с быстрым экспоненциальным затуханием.
    На ПК не загружается через Kivy SoundLoader (ffpyplayer/SDL2);
    повторные вызовы возвращают кэш.
    """
    global _CLICK_SOUND
    if _CLICK_SOUND is not None:
        return _CLICK_SOUND
    try:
        sample_rate = 22050
        duration = 0.025          # 25 мс
        freq = 950.0              # тонкий писк, не режет слух
        n_samples = int(sample_rate * duration)
        frames = []
        for i in range(n_samples):
            t = i / sample_rate
            env = math.exp(-t * 50.0)  # быстрое затухание
            value = 0.6 * math.sin(2.0 * math.pi * freq * t) * env
            value = max(-1.0, min(1.0, value))
            frames.append(struct.pack('<h', int(value * 32767)))
        fd, path = tempfile.mkstemp(suffix='.wav')
        os.close(fd)
        with wave.open(path, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(b''.join(frames))
        if platform != 'android':
            # ПК — путь отдаётся в play_sfx_pc (audio_engine), без SoundLoader.
            _CLICK_SOUND = path
        else:
            # Android — ленивый импорт SoundLoader только внутри Android-ветки.
            from kivy.core.audio import SoundLoader
            _CLICK_SOUND = SoundLoader.load(path)
        try:
            os.remove(path)
        except Exception:
            pass
    except Exception:
        _CLICK_SOUND = None
    return _CLICK_SOUND


def _click_play(volume):
    """Произвести щелчок с учётом текущей громкости 0..1."""
    snd = _get_click_sound()
    if snd is None:
        return
    try:
        if platform != 'android':
            from audio_engine import play_sfx_pc
            play_sfx_pc(snd, volume=max(0.0, min(1.0, float(volume))))
        else:
            snd.volume = max(0.0, min(1.0, float(volume)))
            snd.play()
    except Exception:
        pass

KEY_ENTER = (13, 271)
KEY_ESC = 27
KEY_UP, KEY_DOWN = 273, 274
KEY_LEFT, KEY_RIGHT = 276, 275
KEY_MINUS = (45, 269)
KEY_PLUS = (61, 270, 107)

COL_NEON_WHITE = (1.0, 1.0, 1.0, 1.0)
COL_NEON_CYAN = (0.0, 0.95, 1.0, 1.0)
COL_NEON_SUBTLE = (0.3, 0.7, 0.8, 0.9)
COL_SELECTED = (0.0, 1.0, 1.0, 1.0)  # выбранный трек: чистый циан [0, 1, 1, 1]

VOL_STEP = 0.1

# --- задержка аудио (мс) и дополнительный масштаб объектов (%) ---
OFFSET_MIN = -500
OFFSET_MAX = 500
OFFSET_STEP = 100      # кнопки «-100» / «+100»
SCALE_MIN = -50        # объекты не исчезают в ноль
SCALE_MAX = 100
SCALE_STEP = 10        # кнопки «-100%» / «+100%» (безопасный шаг в рамках диапазона)

FX_KINDS = ('star', 'cube', 'water')
FX_LABELS = {
    'star': 'Звезда-сфера',
    'cube': 'Кубик-Рубик',
    'water': 'Водяной пузырь',
}



class MenuItem(Widget):
    """Один пункт меню: текст + неоновый чекбокс справа."""

    def __init__(self, text, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (None, None)
        self.text = text
        self._selected = False   # выбран клавиатурой — ярко-белый с неоном
        self._fx_kind = None
        self._fx_active = False
        self._texture = None
        self._pressed = False        # нажатие (сенсор) — вспышка текста
        self._press_event = None     # scheduled Clock-сброс вспышки
        self._build()

    # ------------------------------------------------------------------ #
    def _build(self):
        cl = CoreLabel(text=self.text, font_size=_sc(20), bold=True)
        cl.refresh()
        self._texture = cl.texture
        self.size = cl.texture.size
        self._redraw()  # мгновенная отрисовка после создания текстуры

    def set_fx(self, kind, active):
        """Привязать чекбокс к пункту (для подменю Эффекты)."""
        self._fx_kind = kind
        self._fx_active = active
        self._redraw()

    def set_pos(self, x, y):
        self.pos = (x, y)
        self._redraw()

    def set_selected(self, selected):
        """Клавиатурный выбор (только один пункт selected=True)."""
        if self._selected != selected:
            self._selected = selected
            self._redraw()

    # ------------------------------------------------------------------ #
    def _redraw(self):
        """Перерисовать пункт в соответствии с текущим состоянием."""
        self.canvas.clear()
        with self.canvas:
            # --- текст: единый стиль, без ховера ---
            if self._pressed:
                # короткая вспышка яркости текста при нажатии
                Color(1.0, 1.0, 1.0, 1.0)
                for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2),
                               (-1, -1), (-1, 1), (1, -1), (1, 1)):
                    Rectangle(texture=self._texture,
                              pos=(self.pos[0] + dx, self.pos[1] + dy),
                              size=self.size)
                Rectangle(texture=self._texture, pos=self.pos, size=self.size)
                fill = None
            elif self._selected:
                # клавиатурный выбор — яркий неон
                Color(*COL_SELECTED)
                for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2),
                               (-1, -1), (-1, 1), (1, -1), (1, 1)):
                    Rectangle(texture=self._texture,
                              pos=(self.pos[0] + dx, self.pos[1] + dy),
                              size=self.size)
                fill = COL_SELECTED
            else:
                Color(*COL_NEON_SUBTLE)
                Rectangle(texture=self._texture, pos=self.pos, size=self.size)
                fill = None
            if fill:
                Color(*fill)
                Rectangle(texture=self._texture, pos=self.pos, size=self.size)

            # --- неоновый чекбокс-квадрат справа ---
            if self._fx_kind is not None:
                bs = _sc(22.0)
                bx = self.pos[0] + self.size[0] + _sc(14.0)
                by = self.pos[1] + (self.size[1] - bs) * 0.5

                if self._fx_active:
                    Color(*COL_NEON_CYAN)
                    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2),
                                   (-1, -1), (-1, 1), (1, -1), (1, 1)):
                        Rectangle(pos=(bx + dx, by + dy), size=(bs, bs))
                    Color(*COL_NEON_WHITE)
                    Rectangle(pos=(bx, by), size=(bs, bs))
                else:
                    Color(*COL_NEON_SUBTLE)
                    Line(points=[bx, by, bx + bs, by], width=_sc(1.5))
                    Line(points=[bx + bs, by, bx + bs, by + bs], width=_sc(1.5))
                    Line(points=[bx + bs, by + bs, bx, by + bs], width=_sc(1.5))
                    Line(points=[bx, by + bs, bx, by], width=_sc(1.5))


class _NeonSquare(Widget):
    """Квадратная неоновая кнопка с двухстрочной подписью (например, «-100\nмс»).

    Рисует лёгкую полупрозрачную заливку, неоновую рамку COL_NEON_CYAN и
    анимацию нажатия/отжатия. Срабатывает с первого касания с учётом
    менюного _touch_lock_until. Состояние никогда не залипает.
    """

    _press_anim = NumericProperty(0.0)  # 0.0 (отжата) .. 1.0 (нажата)

    def __init__(self, text, action, cx, cy, size=None, menu=None, **kw):
        super().__init__(**kw)
        # жёсткая фиксация: кнопка не раздувается на весь экран
        self.size_hint = (None, None)
        sq = _sc(88.0)
        self.size = (sq, sq)
        self.pos = (cx - sq * 0.5, cy - sq * 0.5)
        self.action = action
        self.menu = menu
        self._pressed = False
        self._press_anim = 0.0
        self.bind(_press_anim=lambda *a: self._redraw())
        cl = CoreLabel(text=text, font_size=_sc(16), bold=True)
        cl.refresh()
        self._texture = cl.texture
        self._text_size = cl.texture.size
        self._redraw()

    def _redraw(self):
        # жёсткая фиксация размера: никакого растяжения на весь родитель
        self.size_hint = (None, None)
        sq = _sc(88.0)
        self.size = (sq, sq)
        x, y = self.pos
        w, h = self.size
        # сжатие при нажатии: рамка и текст сжимаются внутрь на _sc(7.0) * _press_anim
        pad = _sc(7.0) * self._press_anim
        inner_w = max(1.0, w - 2.0 * pad)
        inner_h = max(1.0, h - 2.0 * pad)
        self.canvas.clear()
        with self.canvas:
            # прозрачный фон — никакой заливки
            # неоновая рамка: толщина и цвет всегда статичны, без свечений
            Color(*COL_NEON_CYAN)
            Line(rectangle=(x + pad, y + pad, inner_w, inner_h), width=_sc(2.0))
            # двухстрочная подпись по центру квадрата, пропорционально сжимается
            Color(*COL_NEON_WHITE)
            text_scale = 1.0 - 0.30 * self._press_anim
            tw = self._text_size[0] * text_scale
            th = self._text_size[1] * text_scale
            cx = x + w * 0.5
            cy = y + h * 0.5
            Rectangle(texture=self._texture,
                      pos=(cx - tw * 0.5, cy - th * 0.5),
                      size=(tw, th))

    def on_touch_down(self, touch):
        if self.collide_point(touch.x, touch.y):
            self._pressed = True
            if self.menu is not None:
                self.menu._touch_lock_until = time.monotonic() + 0.30
            self.action()
            _click_play(self.menu.volume if self.menu else 1.0)
            self._redraw()
            # отменяем предыдущую анимацию и запускаем нажатие -> отжатие
            Animation.cancel_all(self)
            self._press_anim = 0.0
            anim = Animation(_press_anim=1.0, d=0.07, t='out_quad')
            anim += Animation(_press_anim=0.0, d=0.09, t='in_quad')
            anim.start(self)
            return True
        return False

    def on_touch_up(self, touch):
        if self._pressed:
            self._pressed = False
        return True


class MenuWidget(FloatLayout):
    """Виджет меню: пункты, ховер, клавиатурная навигация.
    Режимы: main / tracks / effects / options / sound.

    on_play(track)  — старт выбранного трека (track = Track-объект)
    on_exit()       — выход из приложения
    on_volume(v)    — установить громкость 0..1
    on_effects(kind)— включить демо-режим (kind='both' или конкретный FX_KINDS)
    """

    def __init__(self, on_play=None, on_exit=None, on_volume=None,
                 on_effects=None, on_exit_effects=None,
                 on_offset_change=None, on_scale_change=None,
                 on_scale_mode=None, on_difficulty=None, progress=None,
                 **kw):
        super().__init__(**kw)
        self.size = Window.size
        self.pos = (0, 0)
        self.on_play = on_play or (lambda _t: None)
        self.on_exit = on_exit or (lambda: None)
        self.on_volume = on_volume or (lambda _v: None)
        self.on_effects = on_effects or (lambda _k: None)
        self.on_exit_effects = on_exit_effects or (lambda: None)
        self.on_offset_change = on_offset_change or (lambda _v: None)
        self.on_scale_change = on_scale_change or (lambda _v: None)
        self.on_scale_mode = on_scale_mode or (lambda _entering: None)
        self.on_difficulty = on_difficulty or (lambda _d: None)
        self.progress = progress
        self._track_carousel = None
        # Меню НЕ хранит ссылку на GameWidget — никакого спавна объектов!

        self.active = True
        self.mode = 'main'
        self.tracks = tracklib.list_tracks()
        self.track_idx = 0
        self.volume = 0.8
        self.audio_offset_ms = 0      # задержка аудио, мс (-500 .. +500)
        self.user_scale_pct = 0       # дополнительный масштаб объектов, % (-50 .. +100)
        self.spawn_mode = 'auto'      # 'auto' | 'pc' | 'android'
        self.status = ''
        self._rows = []
        self._items = []
        self._fx_active = {'star': True, 'cube': False, 'water': False, 'neutron': True}
        self._sel = -1          # -1 = клавиатурный выбор не активен (сенсорный экран)
        self._touch_lock_until = 0.0   # кулдаун защиты от сквозного клика (сек)
        self._neon_squares = []        # квадратные неоновые кнопки (offset / scale)
        self._drag_target = None       # 'planet' | 'ring' | 'ast' | None
        self._drag_last = (0.0, 0.0)
        self._planet_vel = [0.0, 0.0]
        self._ring_vel = [0.0, 0.0]
        self._ast_vel = [0.0, 0.0]

        Window.bind(on_key_down=self._on_key)
        Window.bind(size=self._on_window_resize)
        self._space_bg = MenuSpaceBgEffect(size=Window.size, pos=(0, 0), size_hint=(None, None))
        self.add_widget(self._space_bg, index=len(self.children))
        self.rebuild()

        # --- виртуальные часы для неоновой пульсации заголовка ---
        self._fx_clock = 0.0
        # кэш текстур для экрана «Об игре»
        self._about_textures = None
        self._redraw_bg()

        # скрыть системную стрелку Windows при запуске меню (нет двойных стрелок)
        self._set_win_cursor(False)

    def _set_win_cursor(self, visible: bool) -> None:
        """Жёстко скрыть/показать системную стрелку Windows через WinAPI.

        Window.show_cursor = False сбрасывается SDL2 при переходе в
        фуллскрин и обратно, поэтому гасим счётчик ShowCursor() до конца.
        """
        if sys.platform.startswith('win'):
            if visible:
                while ctypes.windll.user32.ShowCursor(True) < 0:
                    pass
            else:
                while ctypes.windll.user32.ShowCursor(False) >= 0:
                    pass
        Window.show_cursor = visible

    def _on_window_resize(self, *args):
        """При изменении размера окна (в т.ч. фуллскрин <-> окно) прижать меню
        к новому размеру экрана и перестроить, если меню отображается."""
        self.size = Window.size
        self.pos = (0, 0)
        self._redraw_bg()
        if getattr(self, '_space_bg', None) is not None:
            self._space_bg.size = Window.size
            self._space_bg.pos = (0, 0)
        if self.parent is not None:
            self.rebuild()

    def _redraw_bg(self):
        """Перерисовать фон (заголовок SOUNDGRIP + звёзды) под актуальный
        размер окна. Очищает старые инструкции фона, чтобы не затереть
        дочерние виджеты."""
        scale = max(0.5, float(Window.height) / 600.0)

        # --- удаляем старую группу заголовка с основного canvas, если была ---
        if hasattr(self, '_title_group'):
            try:
                self.canvas.remove(self._title_group)
            except ValueError:
                pass

        self._title_group = InstructionGroup()
        # --- крупный заголовок игры "SOUNDGRIP" (верх экрана) ---
        self._title_cl = CoreLabel(text='SOUNDGRIP', font_size=54.0 * scale, bold=True)
        self._title_cl.refresh()
        self._title_tex = self._title_cl.texture
        self._title_size = self._title_tex.size
        self._title_pos = (Window.width * 0.5 - self._title_size[0] * 0.5,
                           Window.height * 0.83)

        # --- постоянное яркое неоновое glow-свечение заголовка (контур) ---
        self._title_group.add(Color(*COL_NEON_CYAN))
        for dx, dy in ((-4, 0), (4, 0), (0, -4), (0, 4),
                       (-3, -3), (-3, 3), (3, -3), (3, 3),
                       (-2, 0), (2, 0), (0, -2), (0, 2),
                       (-1, -1), (-1, 1), (1, -1), (1, 1)):
            self._title_group.add(Rectangle(texture=self._title_tex,
                          pos=(self._title_pos[0] + dx, self._title_pos[1] + dy),
                          size=self._title_size))
        # --- сам заголовок: яркая_fill с пульсирующей альфой ---
        self.title_color = Color(1.0, 1.0, 1.0, 1.0)
        self._title_group.add(self.title_color)
        self._title_group.add(Rectangle(texture=self._title_tex,
                      pos=self._title_pos, size=self._title_size))
        self.canvas.add(self._title_group)

        # --- фоновые звёзды главного меню (данные для анимации в update) ---
        self.menu_stars = []
        for _ in range(150):
            self.menu_stars.append({
                'x': random.uniform(0, Window.width),
                'y': random.uniform(0, Window.height),
                'size': random.uniform(1.0, 2.4),
                'speed': random.uniform(2.0, 8.0),
                'color': random.choice([
                    (0.4, 0.9, 1.0, 0.3),   # мягкий бирюзовый
                    (0.6, 1.0, 0.6, 0.3),   # неон-лайн
                    (0.9, 0.9, 1.0, 0.3),   # бледный белый
                ]),
            })

    # ------------------------------------------------------------------ #
    # Жизненный цикл -- показ / скрытие / переходы режимов
    # ------------------------------------------------------------------ #
    def show(self, track=None):
        """Вернуться в главное меню (вызывается из main.py show_menu)."""
        self.active = True
        self._set_win_cursor(False)
        self.mode = 'main'
        self._sel = -1
        self.status = self._track_status()
        self.refresh(track, self.volume)

    def hide(self):
        self.active = False
        self._set_win_cursor(True)

    def refresh(self, track=None, volume=None):
        if volume is not None:
            self.volume = max(0.0, min(1.0, float(volume)))
        if track is not None:
            try:
                self.track_idx = self.tracks.index(track)
            except ValueError:
                pass
        self.rebuild()

    def set_status(self, text):
        self.status = text

    def set_volume(self, v):
        self.volume = max(0.0, min(1.0, float(v)))
        try:
            self.on_volume(self.volume)
        except Exception:
            pass


    # ------------------------------------------------------------------ #
    # Построение пунктов меню
    # ------------------------------------------------------------------ #
    def _track_status(self):
        if not self.tracks:
            return 'положи mp3 в папку игры'
        t = self.tracks[self.track_idx]
        return ('выбран: %s   %s'
                % (t.title,
                   'карта готова' if t.has_map else 'карту соберу при старте'))

    def rebuild(self):
        """Перестроить меню для текущего self.mode и self._rows."""
        self._redraw_bg()
        self.clear_widgets()
        self.add_widget(self._space_bg, index=len(self.children))
        self._space_bg.size = Window.size
        self._space_bg.pos = (0, 0)
        if self.mode in ('effects_stars', 'effects_neutron'):
            self._space_bg.opacity = 0.35
        else:
            self._space_bg.opacity = 1.0
        self._items = []
        self._track_carousel = None

        # Масштаб шрифтов и позиций от актуальной высоты окна
        scale = Window.height / 600.0

        # --- определяем строки для текущего режима ---
        if self.mode == 'effects':
            self._rows = [
                ('Звёзды', self._open_effects_stars, None),
                ('Нейтронная звезда', self._open_effects_neutron, None),
                ('Назад', self.back, None),
            ]
            self.status = 'эффекты: выберите категорию'
        elif self.mode == 'effects_stars':
            self._rows = []
            for kind in FX_KINDS:
                self._rows.append(
                    (FX_LABELS[kind],
                     lambda k=kind: self._fx_toggle(k),
                     kind))
            self._rows.append(('Назад', self._back_to_effects, None))
            self.status = 'неоновый квадрат = эффект включён в игре'
        elif self.mode == 'effects_neutron':
            self._rows = [
                ('Нейтронная звезда', lambda: self._fx_toggle('neutron'), 'neutron'),
                ('Назад', self._back_to_effects, None),
            ]
            self.status = 'живая демо-модель на витрине'
        elif self.mode == 'sound':
            self._rows = [
                ('Назад', self.back, None),
            ]
            self.status = 'Громкость: %d%%' % round(self.volume * 100)
            self._build_sound_controls()
        elif self.mode == 'offset':
            self._rows = [
                ('Сброс', self._offset_reset, None),
                ('Назад', self.back, None),
            ]
            self.status = 'Задержка звука: %d мс' % self.audio_offset_ms
            self._build_offset_controls()
        elif self.mode == 'scale':
            self._rows = [
                ('Сброс', self._scale_reset, None),
                ('Назад', self.back, None),
            ]
            self.status = 'Масштаб: %d%%' % self.user_scale_pct
            self._build_scale_controls()
        elif self.mode == 'options':
            self._rows = [
                ('Графика', self._open_graphics, None),
                ('Звук и вибрация', self._open_sound, None),
                ('Задержка звука', self._open_offset, None),
                ('Масштаб', self._open_scale, None),
            ]
            if DEV_MODE:
                self._rows.append(('Режим: %s' % self._spawn_mode_label(), self._cycle_spawn_mode, None))
            self._rows.append(('Назад', self.back, None))
            self.status = 'Настройки'
        elif self.mode == 'graphics':
            # настройки графики доступны только на ПК
            if platform == 'android':
                self._rows = [('Назад', self._open_options, None)]
            else:
                self._rows = [
                    ('Полный экран', lambda: self._set_display('fullscreen'), 'disp_fullscreen'),
                    ('1920 × 1080',  lambda: self._set_display('1920x1080'),  'disp_1920x1080'),
                    ('1600 × 900',   lambda: self._set_display('1600x900'),   'disp_1600x900'),
                    ('1280 × 720',   lambda: self._set_display('1280x720'),   'disp_1280x720'),
                    ('960 × 600',    lambda: self._set_display('960x600'),    'disp_960x600'),
                    ('Назад',        self._open_options, None),
                ]
            self.status = 'Графика'
        elif self.mode == 'tracks':
            self._rows = [('Назад', self.back, None)]
            self.status = self._track_status()
            self._track_carousel = TrackCarouselView(
                tracks=self.tracks, progress=self.progress,
                on_play=self.on_play, on_difficulty=self.on_difficulty,
                initial_idx=self.track_idx,
                size=Window.size, pos=(0, 0), size_hint=(None, None))
            self.add_widget(self._track_carousel)
        elif self.mode == 'main':
            self._rows = [
                ('Выбор уровня', self._open_tracks, None),
                ('Эффекты',       self._open_effects, None),
                ('Настройки',     self._open_options, None),
                ('Об игре',       self._open_about, None),
                ('Выход',         self.on_exit, None),
            ]
            self.status = self._track_status()
        elif self.mode == 'about':
            self._rows = [
                ('Назад', self.back, None),
            ]
            self.status = 'О игре'

        # --- некликабельный неоновый заголовок текущего подменю ---
        # (под логотипом SOUNDGRIP на высоте 0.75 экрана; не обрабатывает касания)
        if self.mode != 'main':
            _submenu_titles = {
                'tracks': 'ВЫБОР УРОВНЯ',
                'effects': 'ЭФФЕКТЫ',
                'effects_stars': 'ЭФФЕКТЫ ЗВЁЗД',
                'effects_neutron': 'НЕЙТРОННАЯ ЗВЕЗДА',
                'options': 'НАСТРОЙКИ',
                'graphics': 'ГРАФИКА',
                'sound': 'ЗВУК И ВИБРАЦИЯ',
                'offset': 'ЗАДЕРЖКА ЗВУКА',
                'scale': 'МАСШТАБ',
                'about': 'ОБ ИГРЕ',
            }
            _title_text = _submenu_titles.get(self.mode)
            if _title_text:
                _cl = CoreLabel(
                    text=_title_text, font_size=24 * scale, bold=True, italic=True)
                _cl.refresh()
                _tw, _th = _cl.texture.size
                self._submenu_title = Label(
                    text=_title_text,
                    font_size=24 * scale,
                    bold=True,
                    italic=True,
                    color=(0.55, 0.90, 1.0, 0.92),
                    size_hint=(None, None),
                    size=(_tw, _th),
                )
                self._submenu_title.pos = (
                    Window.width * 0.5 - _tw * 0.5,
                    Window.height * 0.75 - _th * 0.5,
                )
                # тонкая горизонтальная линия под заголовком
                with self._submenu_title.canvas.before:
                    Color(0.55, 0.90, 1.0, 0.92)
                    Line(points=[0, -10, _tw, -10], width=1.1)
                self.add_widget(self._submenu_title)

        # --- создаём пункты ---
        start_y = min(Window.height * 0.65, Window.height * 0.44 + len(self._rows) * 56 * scale * 0.5)
        for i, row in enumerate(self._rows):
            text = row[0]
            action = row[1]
            fx_kind = row[2] if len(row) > 2 else None
            mi = MenuItem(text=text)
            if fx_kind is not None:
                if self.mode == 'graphics':
                    # неоновый квадратик горит напротив активного разрешения
                    cur_mode = self.progress.get_display_mode() if self.progress is not None else 'fullscreen'
                    mi.set_fx(fx_kind, 'disp_' + cur_mode == fx_kind)
                else:
                    mi.set_fx(fx_kind, self._fx_active.get(fx_kind, False))
            tw, th = mi._texture.size
            mi.size = (tw, th)
            cx = Window.width * 0.5
            if self.mode == 'sound':
                # кнопку «Назад» опускаем вниз, под слайдер и тумблер вибрации
                y = Window.height * 0.18
                x = cx - tw * 0.5
            elif self.mode == 'about':
                # кнопку «Назад» ставим ниже последней белой строки
                # («Музыка — ParagonX9, Sparkler») на один шаг _sc(56)
                cy = Window.height * 0.55
                line_h = 34 * scale
                total_h = 3 * line_h
                start_y = cy + total_h * 0.5
                cl = CoreLabel(text='Музыка — ParagonX9, Sparkler', font_size=24 * scale, bold=False)
                cl.refresh()
                th_text = cl.texture.size[1]
                bottom_text_y = start_y - 2 * line_h - th_text * 0.5
                y = bottom_text_y - 56 * scale
                x = cx - tw * 0.5
            elif self.mode == 'tracks':
                # кнопку «Назад» опускаем вниз, под каруселью треков
                y = Window.height * 0.14
                x = cx - tw * 0.5
            elif self.mode in ('offset', 'scale'):
                # «Сброс» — под квадратными неоновыми кнопками,
                # «Назад» — снизу. Для offset блок по центру (0.50 * W),
                # для scale — в левой зоне (0.30 * Window.width).
                # «Назад» в scale строго по центру экрана (0.50 * Window.width).
                if self.mode == 'offset':
                    ccx = Window.width * 0.5
                else:  # scale — левая зона
                    ccx = Window.width * 0.30
                if i == 0:
                    y = Window.height * 0.40
                    x = ccx - tw * 0.5
                else:
                    y = Window.height * 0.18
                    if self.mode == 'scale':
                        # «Назад» строго по центру экрана
                        x = Window.width * 0.50 - tw * 0.5
                    else:
                        x = ccx - tw * 0.5
            else:
                x = cx - tw * 0.5
                y = start_y - i * 56 * scale
            mi.pos = (x, y)
            mi._redraw()
            self._items.append(mi)
            self.add_widget(mi)

        if self._sel >= 0:
            self._sel = min(self._sel, max(0, len(self._items) - 1))
        # сенсорный экран: ничего не подсвечиваем клавиатурно, пока не нажаты ↑/↓
        if self.mode in ('effects', 'effects_stars', 'effects_neutron', 'scale'):
            # неоном горит только строка текущего активного эффекта;
            # кнопка «Назад» не подсвечивается
            for i, mi in enumerate(self._items):
                kind = self._rows[i][2] if i < len(self._rows) else None
                mi.set_selected(kind is not None and bool(self._fx_active.get(kind, False)))
        elif self.mode == 'graphics':
            # неоном горит строка текущего активного разрешения
            cur_mode = self.progress.get_display_mode() if self.progress is not None else 'fullscreen'
            for i, mi in enumerate(self._items):
                kind = self._rows[i][2] if i < len(self._rows) else None
                mi.set_selected(kind is not None and kind == 'disp_' + cur_mode)
        elif self._sel >= 0:
            self.select(self._sel)
        else:
            for mi in self._items:
                mi.set_selected(False)

    # ------------------------------------------------------------------ #
    # Подменю: переходы
    # ------------------------------------------------------------------ #
    def _open_tracks(self):
        """FIX #2: переключить на экран выбора мелодии (треки)."""
        self.mode = 'tracks'
        self.status = self._track_status()
        self._sel = -1
        self.rebuild()
        if getattr(self, '_track_carousel', None) is not None:
            self._track_carousel.refresh_stats()

    def _open_effects(self):
        """Открыть корневой экран выбора категории эффектов."""
        self.mode = 'effects'
        self.status = 'эффекты: выберите категорию'
        self._sel = -1
        self.rebuild()

    def _open_effects_stars(self):
        """Подкатегория «Звёзды»: чекбоксы star / cube / water."""
        self.mode = 'effects_stars'
        self.status = 'неоновый квадрат = эффект включён в игре'
        self._sel = -1
        self.rebuild()
        active_kind = next((k for k in FX_KINDS if self._fx_active.get(k, False)),
                           FX_KINDS[0])
        self.on_effects(active_kind)

    def _open_effects_neutron(self):
        """Подкатегория «Нейтронная звезда»: живая демо-модель на витрине."""
        self.mode = 'effects_neutron'
        self.status = 'живая демо-модель на витрине'
        self._sel = -1
        self.rebuild()
        self.on_effects('neutron')

    def _back_to_effects(self):
        """Вернуться из подкатегории эффектов в корень."""
        self.mode = 'effects'
        self.status = 'эффекты: выберите категорию'
        self._sel = -1
        self.rebuild()

    def show_effects(self, kind='both'):
        """Вызывается из main.py start_effects после показа демо-поля."""
        self.active = True
        if kind == 'neutron':
            self.mode = 'effects_neutron'
        elif kind in ('star', 'cube', 'water'):
            self.mode = 'effects_stars'
        else:
            self.mode = 'effects'
        self.status = 'неоновый квадрат = эффект включён в игре'
        self._sel = -1
        self.rebuild()

    def _open_sound(self):
        self.mode = 'sound'
        self.status = 'Громкость: %d%%' % round(self.volume * 100)
        self._sel = -1
        self.rebuild()

    def _open_offset(self):
        """Экран задержки аудио: кнопки -100 / +100 мс, диапазон -500 .. +500."""
        self.mode = 'offset'
        self.status = 'Задержка звука: %d мс' % self.audio_offset_ms
        self._sel = -1
        self.rebuild()

    def _open_scale(self):
        """Экран дополнительного масштаба: кнопки -100% / +100%, диапазон -50% .. +100%."""
        self.mode = 'scale'
        try:
            self.on_scale_mode(True)
        except Exception:
            pass
        self.status = 'Масштаб: %d%%' % self.user_scale_pct
        self._sel = -1
        self.rebuild()

    def _spawn_mode_label(self):
        """Человекочитаемая метка режима спавна для отображения в меню."""
        if self.spawn_mode == 'pc':
            return 'ПК'
        if self.spawn_mode == 'android':
            return 'Android'
        return 'Авто'

    def _cycle_spawn_mode(self):
        """Переключить режим спавна по кругу и синхронизировать с приложением."""
        order = ('auto', 'pc', 'android')
        idx = order.index(self.spawn_mode) if self.spawn_mode in order else 0
        self.spawn_mode = order[(idx + 1) % len(order)]
        app = App.get_running_app()
        if app is not None and hasattr(app, '_on_spawn_mode_change'):
            app._on_spawn_mode_change(self.spawn_mode)
        self.rebuild()

    def _open_options(self):
        """Войти в раздел «Настройки»: 3 подраздела + кнопка «На назад»."""
        self.mode = 'options'
        self.status = 'Настройки'
        self._sel = -1
        self.rebuild()

    def _open_graphics(self):
        """Экран настроек графики: выбор режима отображения (только ПК)."""
        if platform == 'android':
            return
        self.mode = 'graphics'
        self.status = 'Графика'
        self._sel = -1
        self.rebuild()

    def _set_display(self, mode_key):
        """Сохранить выбранный режим экрана и применить его."""
        if self.progress is not None:
            self.progress.set_display_mode(mode_key)
        apply_display_mode(mode_key)
        Clock.schedule_once(lambda _dt: self._on_window_resize(), 0.05)

    def _open_about(self):
        """Экран «Об игре»: текст информации + кнопка «Назад»."""
        self.mode = 'about'
        self.status = 'О игре'
        self._sel = -1
        self.rebuild()

    def back(self):
        # защита от сквозного/двойного нажатия
        self._touch_lock_until = time.monotonic() + 0.30
        if self.mode == 'about':
            self.mode = 'main'
            self.status = self._track_status()
            self._sel = -1
            self.rebuild()
            return
        if self.mode == 'main':
            self.on_exit()
            return
        # из разделов настроек возвращаемся в «Настройки»
        if self.mode in ('sound', 'offset', 'scale'):
            if self.mode == 'scale':
                try:
                    self.on_scale_mode(False)
                except Exception:
                    pass
            self.mode = 'options'
            self.status = 'Настройки'
            self._sel = -1
            self.rebuild()
            return
        # из подкатегорий эффектов — обратно в корень Эффектов (демо не останавливаем)
        if self.mode == 'effects_stars':
            self.mode = 'effects'
            self.status = 'эффекты: выберите категорию'
            self._sel = -1
            self.rebuild()
            return
        if self.mode == 'effects_neutron':
            self.mode = 'effects'
            self.status = 'эффекты: выберите категорию'
            self._sel = -1
            self.rebuild()
            return
        # из подменю Эффекты игра НЕ закрывается: вызываем on_exit_effects
        # (если задан) и возвращаемся в главное меню.
        # on_exit() срабатывает только от «Выход» / Esc в главном меню.
        if self.mode == 'effects':
            try:
                self.on_exit_effects()
            except Exception:
                pass
        self.mode = 'main'
        self.status = self._track_status()
        self._sel = -1
        self.rebuild()

    def bump_volume(self, delta):
        self.volume = max(0.0, min(1.0, self.volume + delta))
        # слайдер связан через bind — в режиме 'sound' не перестраиваем
        # всё меню, иначе слайдер будет мигать при каждом нажатии
        if self.mode != 'sound':
            self.rebuild()
        self.status = 'Громкость: %d%%' % round(self.volume * 100)
        if getattr(self, 'volume_slider', None) is not None:
            self.volume_slider.value = self.volume
        try:
            self.on_volume(self.volume)
        except Exception:
            pass

    # ------------------------------------------------------------------ #
    # Настройки: задержка аудио и масштаб объектов
    # ------------------------------------------------------------------ #
    def _offset_inc(self):
        self.audio_offset_ms = min(OFFSET_MAX, self.audio_offset_ms + OFFSET_STEP)
        self._refresh_offset_label()
        self.status = 'Задержка звука: %d мс' % self.audio_offset_ms
        try:
            self.on_offset_change(self.audio_offset_ms)
        except Exception:
            pass

    def _offset_dec(self):
        self.audio_offset_ms = max(OFFSET_MIN, self.audio_offset_ms - OFFSET_STEP)
        self._refresh_offset_label()
        self.status = 'Задержка звука: %d мс' % self.audio_offset_ms
        try:
            self.on_offset_change(self.audio_offset_ms)
        except Exception:
            pass

    def _refresh_offset_label(self):
        if getattr(self, 'offset_lbl', None) is not None:
            self.offset_lbl.text = '%d мс' % self.audio_offset_ms

    def _scale_inc(self):
        self.user_scale_pct = min(SCALE_MAX, self.user_scale_pct + SCALE_STEP)
        self._refresh_scale_label()
        self.status = 'Масштаб: %d%%' % self.user_scale_pct
        try:
            self.on_scale_change(self.user_scale_pct)
        except Exception:
            pass

    def _scale_dec(self):
        self.user_scale_pct = max(SCALE_MIN, self.user_scale_pct - SCALE_STEP)
        self._refresh_scale_label()
        self.status = 'Масштаб: %d%%' % self.user_scale_pct
        try:
            self.on_scale_change(self.user_scale_pct)
        except Exception:
            pass

    def _refresh_scale_label(self):
        if getattr(self, 'scale_lbl', None) is not None:
            self.scale_lbl.text = '%d%%' % self.user_scale_pct

    def _offset_reset(self):
        """Сброс задержки звука в 0 мс и вызов on_offset_change(0)."""
        self.audio_offset_ms = 0
        self._refresh_offset_label()
        self.status = 'Задержка звука: 0 мс'
        try:
            self.on_offset_change(0)
        except Exception:
            pass

    def _scale_reset(self):
        """Сброс масштаба в 0% и вызов on_scale_change(0)."""
        self.user_scale_pct = 0
        self._refresh_scale_label()
        self.status = 'Масштаб: 0%'
        try:
            self.on_scale_change(0)
        except Exception:
            pass

    # ------------------------------------------------------------------ #
    # Экран «Звук»: слайдер громкости + тумблер вибрации (Android UX)
    # ------------------------------------------------------------------ #
    def _build_sound_controls(self):
        """Построить слайдер громкости и тумблер вибрации на экране 'sound'."""
        # Подстраховка от дублей, если метод вызван вне rebuild()
        for attr in ('volume_slider', 'vib_switch', 'vib_lbl'):
            w = getattr(self, attr, None)
            if w is not None:
                try:
                    self.remove_widget(w)
                except Exception:
                    pass
                setattr(self, attr, None)

        # --- горизонтальный слайдер громкости 0..1 ---
        self.volume_slider = Slider(
            min=0, max=1, value=self.volume,
            size_hint=(0.85, None), height=_sc(44),
            pos_hint={'center_x': 0.5, 'center_y': 0.70},
        )
        self.volume_slider.bind(value=self._on_volume_slider)
        self.add_widget(self.volume_slider)

        # --- текущее значение громкости ---
        self.vol_lbl = Label(
            text='Громкость: %d%%' % round(self.volume * 100),
            font_size=_sc(18),
            size_hint=(None, None), size=(_sc(220), _sc(28)),
            pos_hint={'center_x': 0.5, 'center_y': 0.63},
        )
        self.add_widget(self.vol_lbl)

        # --- тумблер вибрации ---
        app = App.get_running_app()
        vib_enabled = bool(getattr(app, 'vibration_enabled', True))
        self.vib_lbl = Label(
            text='Вибрация: %s' % ('ON' if vib_enabled else 'OFF'),
            font_size=_sc(18),
            size_hint=(None, None), size=(_sc(220), _sc(28)),
            pos_hint={'center_x': 0.5, 'center_y': 0.50},
        )
        self.add_widget(self.vib_lbl)

        self.vib_switch = Switch(
            active=vib_enabled,
            size_hint=(None, None), size=(_sc(66), _sc(34)),
            pos_hint={'center_x': 0.5, 'center_y': 0.42},
        )
        self.vib_switch.bind(active=self._on_vib_switch)
        self.add_widget(self.vib_switch)

    def _build_offset_controls(self):
        """Крупное значение задержки аудио + квадратные неоновые кнопки ±100 мс."""
        w = getattr(self, 'offset_lbl', None)
        if w is not None:
            try:
                self.remove_widget(w)
            except Exception:
                pass
        self.offset_lbl = Label(
            text='%d мс' % self.audio_offset_ms,
            font_size=_sc(34),
            size_hint=(None, None), size=(_sc(260), _sc(48)),
            pos_hint={'center_x': 0.5, 'center_y': 0.72},
        )
        self.add_widget(self.offset_lbl)
        self._neon_squares_clear()
        size = _sc(88)
        gap = _sc(20)
        cy = Window.height * 0.52
        cx = Window.width * 0.5
        x1 = cx - size - gap * 0.5
        x2 = cx + gap * 0.5
        self._neon_squares_add('-100\nмс', self._offset_dec, x1 + size * 0.5, cy, size)
        self._neon_squares_add('+100\nмс', self._offset_inc, x2 + size * 0.5, cy, size)

    def _build_scale_controls(self):
        """Крупное значение масштаба + квадратные неоновые кнопки ±10 %.
        Весь блок управления — в левой части экрана (центр ≈ 0.32 * Window.width);
        правая половина (x > 0.55 * Window.width) остаётся свободной.
        """
        w = getattr(self, 'scale_lbl', None)
        if w is not None:
            try:
                self.remove_widget(w)
            except Exception:
                pass
        self.scale_lbl = Label(
            text='%d%%' % self.user_scale_pct,
            font_size=_sc(34),
            size_hint=(None, None), size=(_sc(260), _sc(48)),
            pos_hint={'center_x': 0.30, 'center_y': 0.72},
        )
        self.add_widget(self.scale_lbl)
        self._neon_squares_clear()
        size = _sc(88)
        gap = _sc(20)
        cy = Window.height * 0.52
        cx = Window.width * 0.30
        x1 = cx - size - gap * 0.5
        x2 = cx + gap * 0.5
        self._neon_squares_add('-10\n%', self._scale_dec, x1 + size * 0.5, cy, size)
        self._neon_squares_add('+10\n%', self._scale_inc, x2 + size * 0.5, cy, size)

    def _neon_squares_clear(self):
        """Удалить старые квадратные неоновые кнопки перед перестроением."""
        for sq in getattr(self, '_neon_squares', []):
            try:
                self.remove_widget(sq)
            except Exception:
                pass
        self._neon_squares = []

    def _neon_squares_add(self, text, action, cx, cy, size):
        """Добавить одну квадратную неоновую кнопку."""
        sq = _NeonSquare(text=text, action=action, cx=cx, cy=cy, size=size, menu=self)
        self.add_widget(sq)
        self._neon_squares.append(sq)

    def _on_volume_slider(self, instance, value):
        """Слайдер громкости: колбэк приложения (звук управляется через Kivy Sound)."""
        vol = max(0.0, min(1.0, float(value)))
        self.volume = vol
        try:
            self.on_volume(vol)
        except Exception:
            pass
        if getattr(self, 'vol_lbl', None) is not None:
            self.vol_lbl.text = 'Громкость: %d%%' % round(vol * 100)
        self.status = 'Громкость: %d%%' % round(vol * 100)

    def _on_vib_switch(self, instance, active):
        """Тумблер вибрации: флаг сохраняется в приложении."""
        app = App.get_running_app()
        app.vibration_enabled = bool(active)
        if getattr(self, 'vib_lbl', None) is not None:
            self.vib_lbl.text = 'Вибрация: %s' % ('ON' if active else 'OFF')
    # ------------------------------------------------------------------ #
    # FIX #1: toggle эффекта — ТОЛЬКО флаг + колбэк, НИКАКОГО self._game!
    # ------------------------------------------------------------------ #
    def _fx_toggle(self, kind):
        if kind == 'neutron':
            # простой чекбокс: вкл/выкл нейтронной звезды (демо-витрина)
            self._fx_active['neutron'] = not self._fx_active.get('neutron', False)
        else:
            # Радио-кнопки: только один эффект активен одновременно.
            # Всегда остаётся ровно один True — нельзя выключить все эффекты.
            for k in FX_KINDS:
                self._fx_active[k] = (k == kind)
        self.rebuild()
        self.on_effects(kind)

    def set_game(self, game):
        """No-op: меню НЕ хранит ссылку на игру — не спавнит объекты."""
        pass


    # ------------------------------------------------------------------ #
    # Выбор пункта (клавиатура + мышь)
    # ------------------------------------------------------------------ #
    def select(self, idx):
        """Клавиатурный выбор — подсвечивает ТОЛЬКО один пункт."""
        n = len(self._items)
        if n == 0:
            return
        self._sel = idx % n
        for i, mi in enumerate(self._items):
            mi.set_selected(i == self._sel)

    def move(self, d):
        """Переместить выбор на d шагов (↑/↓)."""
        self.select(self._sel + d)

    def activate(self, idx=None):
        """Нажать Enter/Space/клик на пункте.

        idx — индекс строки для мгновенного срабатывания по касанию;
        если None — используется текущий клавиатурный выбор self._sel.
        """
        if not self._items:
            return
        if idx is None:
            idx = self._sel
        if not (0 <= idx < len(self._rows)):
            return
        action = self._rows[idx][1]
        if action:
            action()
        # кулдаун защиты от сквозного/двойного нажатия (сенсорный экран)
        self._touch_lock_until = time.monotonic() + 0.30

    def _press_menu_item(self, mi, idx):
        """Щелчок + вспышка яркости текста пункта; срабатывание после вспышки."""
        self._touch_lock_until = time.monotonic() + 0.30
        _click_play(self.volume)
        mi._pressed = True
        mi._redraw()
        if mi._press_event is not None:
            mi._press_event.cancel()
        mi._press_event = Clock.schedule_once(
            lambda dt: self._release_menu_item(mi, idx), 0.12)

    def _release_menu_item(self, mi, idx):
        mi._press_event = None
        mi._pressed = False
        try:
            mi._redraw()
        except Exception:
            pass
        # срабатывание пункта после короткой вспышки
        self.activate(idx)

    # ------------------------------------------------------------------ #
    # Клавиатурный ввод
    # ------------------------------------------------------------------ #
    def _on_key(self, _win, key, *_a):
        if not self.active:
            return False
        try:
            if self.mode == 'tracks' and self._track_carousel is not None:
                if key == KEY_UP:
                    self._track_carousel.step_track(-1)
                    return True
                if key == KEY_DOWN:
                    self._track_carousel.step_track(+1)
                    return True
                if key == KEY_LEFT:
                    self._track_carousel.step_diff(-1)
                    return True
                if key == KEY_RIGHT:
                    self._track_carousel.step_diff(+1)
                    return True
                if key in KEY_ENTER or key == 32:
                    self._track_carousel.play_selected()
                    return True
            if key == KEY_UP:
                if self._sel < 0:
                    self._sel = 0
                self.move(-1)
                return True
            if key == KEY_DOWN:
                if self._sel < 0:
                    self._sel = 0
                self.move(+1)
                return True
            if key == KEY_ESC:
                if self.mode != 'main':
                    self.back()
                return True
            if key in KEY_ENTER or key == 32:  # Enter или Space
                self.activate()
                return True
            if self.mode == 'effects' and key in (KEY_LEFT, KEY_RIGHT):
                if 0 <= self._sel < len(FX_KINDS):
                    kind = FX_KINDS[self._sel]
                    self._fx_toggle(kind)
                return True
            if self.mode == 'sound':
                if key == KEY_LEFT or key in KEY_MINUS:
                    self.bump_volume(-VOL_STEP)
                    return True
                if key == KEY_RIGHT or key in KEY_PLUS:
                    self.bump_volume(+VOL_STEP)
                    return True
        except Exception:
            pass
        return False

    # ------------------------------------------------------------------ #
    # Мышь / касание
    # ------------------------------------------------------------------ #
    def on_touch_down(self, touch):
        if not self.active:
            return False
        # защита от сквозного/двойного нажатия: игнорируем касания в течение
        # 0.30 с после любого activate() / back()
        if time.monotonic() < self._touch_lock_until:
            return True
        if self.mode == 'tracks' and getattr(self, '_track_carousel', None) is not None:
            if self._track_carousel.on_touch_down(touch):
                return True
        # стандартные виджеты Kivy (Slider, Switch) получают касание первыми
        if super().on_touch_down(touch):
            return True
        # интерактивное вращение Сатурна / астероида мышкой
        h = max(Window.height, 1.0)
        aspect = Window.width / h
        ux = touch.x / h
        uy = touch.y / h
        d_sat = math.hypot(ux - aspect * 0.82, uy - 0.70)
        d_ast = math.hypot(ux - aspect * 0.24, uy - 0.36)
        if d_sat < 0.28:
            self._drag_target = 'planet' if d_sat < 0.13 else 'ring'
            self._drag_last = (touch.x, touch.y)
            return True
        elif d_ast < 0.16:
            self._drag_target = 'ast'
            self._drag_last = (touch.x, touch.y)
            return True
        # любой пункт меню (и «Назад») срабатывает мгновенно с первого касания,
        # без предварительного ховера — с запасом хитбокса под палец.
        pad = _sc(24.0)
        for i, mi in enumerate(self._items):
            x, y = mi.pos
            w, h = mi.size
            if x - pad <= touch.x <= x + w + pad and y - pad <= touch.y <= y + h + pad:
                self._press_menu_item(mi, i)
                return True
        return True

    def on_touch_move(self, touch):
        if self._drag_target is None or self._space_bg is None:
            return super().on_touch_move(touch)
        h = max(Window.height, 1.0)
        dx = (touch.x - self._drag_last[0]) * 0.008
        dy = (touch.y - self._drag_last[1]) * 0.008
        self._drag_last = (touch.x, touch.y)
        if self._drag_target in ('planet', 'ring'):
            # вращение всей системы Сатурна вокруг своей наклонной оси (27°):
            # проекция перемещения курсора на направление экватора
            along = dx * math.cos(0.4712) + dy * math.sin(0.4712)
            self._space_bg.planet_rot[0] += along
            self._space_bg.planet_rot[0] = max(-1.15, min(1.15, self._space_bg.planet_rot[0]))
        elif self._drag_target == 'ast':
            self._space_bg.ast_rot[0] += dy
            self._space_bg.ast_rot[1] += dx
        return True

    def on_touch_up(self, touch):
        self._drag_target = None
        self._planet_vel[0] = 0.0
        self._planet_vel[1] = 0.0
        self._ring_vel[0] = 0.0
        self._ring_vel[1] = 0.0
        self._ast_vel[0] = 0.0
        self._ast_vel[1] = 0.0
        return super().on_touch_up(touch)

    # ------------------------------------------------------------------ #
    def update(self, _dt):
        """Ежекадровая анимация фона и пульсация заголовка (bind в main.py).

        Пункты рисуются в едином стиле, клавиатурный
        выбор задаётся через select() и self._sel.
        """
        if not self.active:
            return

        # --- движение и отрисовка фоновых звёзд (на self.canvas.before, за кнопками) ---
        for star in self.menu_stars:
            star['y'] += star['speed'] * _dt
            if star['y'] > Window.height:
                star['y'] = 0
                star['x'] = random.uniform(0, Window.width)

        self.canvas.before.clear()
        with self.canvas.before:
            for star in self.menu_stars:
                r, g, b, a = star['color']
                # приглушить звёзды в центральной зоне вокруг меню (в 3 раза)
                cx, cy = Window.width * 0.5, Window.height * 0.55
                if (abs(star['x'] - cx) < Window.width * 0.35 and
                        abs(star['y'] - cy) < Window.height * 0.40):
                    a = a / 3.0
                Color(r, g, b, a)
                Ellipse(pos=(star['x'], star['y']), size=(star['size'], star['size']))

        # --- пульсация неонового заголовка "SOUNDGRIP" (всегда) ---
        self._fx_clock += _dt
        self.title_color.a = 0.85 + 0.15 * math.sin(self._fx_clock * 2.0)  # 0.7 .. 1.0

        # --- экран «Об игре»: центрированный блок текста неоном ---
        if self.mode == 'about':
            if self._about_textures is None:
                self._about_textures = []
                lines = [
                    ('SoundGrip  v0.1', COL_NEON_CYAN, True),
                    ('Разработал — IGzort', COL_NEON_WHITE, False),
                    ('Музыка — ParagonX9, Sparkler', COL_NEON_WHITE, False),
                ]
                for text, color, bold in lines:
                    cl = CoreLabel(text=text, font_size=_sc(24), bold=bold)
                    cl.refresh()
                    self._about_textures.append(
                        (cl.texture, cl.texture.size, color))
            cx = Window.width * 0.5
            cy = Window.height * 0.55
            line_h = _sc(34)
            total_h = len(self._about_textures) * line_h
            start_y = cy + total_h * 0.5
            with self.canvas.before:
                for i, (tex, size, color) in enumerate(self._about_textures):
                    Color(*color)
                    Rectangle(
                        texture=tex,
                        pos=(cx - size[0] * 0.5,
                             start_y - i * line_h - size[1] * 0.5),
                        size=size,
                    )

        # --- серебряный курсор-стрелка (только на ПК) ---
        if platform != 'android' and self._space_bg is not None:
            mx, my = Window.mouse_pos
            s = min(Window.width, Window.height) / 720.0
            # удаляем старую группу курсора
            if hasattr(self, '_cursor_group'):
                self.canvas.after.remove(self._cursor_group)
            self._cursor_group = InstructionGroup()
            # верхняя грань стрелки — светлое серебро
            self._cursor_group.add(Color(0.84, 0.87, 0.92, 0.96))
            self._cursor_group.add(Triangle(
                points=[mx, my, mx + 18 * s, my - 4 * s,
                        mx + 11 * s, my - 9 * s]))
            # нижняя грань стрелки — более тёмное серебро
            self._cursor_group.add(Color(0.66, 0.70, 0.76, 0.96))
            self._cursor_group.add(Triangle(
                points=[mx, my, mx + 11 * s, my - 9 * s,
                        mx + 13 * s, my - 21 * s]))
            # тонкий светлый контур по периметру стрелки
            self._cursor_group.add(Color(0.95, 0.98, 1.0, 0.95))
            self._cursor_group.add(Line(
                points=[mx, my, mx + 18 * s, my - 4 * s,
                        mx + 11 * s, my - 9 * s, mx + 13 * s, my - 21 * s,
                        mx, my],
                width=1.0 * s))
            # мягкое голубое свечение по контуру
            self._cursor_group.add(Color(0.15, 0.85, 1.0, 0.35))
            self._cursor_group.add(Line(
                points=[mx, my, mx + 18 * s, my - 4 * s,
                        mx + 11 * s, my - 9 * s, mx + 13 * s, my - 21 * s,
                        mx, my],
                width=2.5 * s))
            self.canvas.after.add(self._cursor_group)
