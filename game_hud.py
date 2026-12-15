# -*- coding: utf-8 -*-
"""HUD-миксин: полоска прогресса, шестерёнка паузы, экран финиша."""

import math
import random
import os

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, PopMatrix, PushMatrix, Quad, Rectangle, Rotate, Scale
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.utils import platform

from constants import *
from constants import _sc
from game_ui import BevelLabel, PauseMenu, PauseMenuItem
from menu import COL_NEON_SUBTLE, COL_NEON_CYAN
from effects import FinishBlackHoleEffect


class GameHudMixin:
    """Миксин с методами HUD и экрана финиша GameWidget."""

    def _layout_bar(self, *_a):
        """Полоска-стадион по центру верхнего края; счёт — в левом углу."""
        _hide_hud = self._is_android_mode() or self.state in ('effects', 'finishing', 'ended') or not getattr(self, 'active', False)
        if _hide_hud:
            self._bar_w.opacity = 0.0
        else:
            self._bar_w.opacity = 1.0
        bw = self.width * PERFECT_BAR_W

        self._bar_w.size = (bw, PERFECT_BAR_H)
        self._bar_w.pos = ((self.width - bw) * 0.5,
                           self.height - PERFECT_BAR_H - PERFECT_BAR_MARGIN)
        self._score_lbl.size_hint = (None, None)
        self._score_lbl.texture_update()
        self._score_lbl.size = self._score_lbl.texture_size
        self._score_lbl.pos = (SCORE_MARGIN,
                               self.height - PERFECT_BAR_MARGIN
                               - self._score_lbl.height)
        if self.state in ('effects', 'finishing', 'ended') or not getattr(self, 'active', False):
            self._score_lbl.opacity = 0.0
        else:
            self._score_lbl.opacity = 1.0
        h_bar = max(2.0, _sc(3.5))
        if hasattr(self, '_pb_bg'):
            self._pb_bg.pos = (self.x, self.height - h_bar)
            self._pb_bg.size = (self.width, h_bar)
            self._pb_fg.pos = (self.x, self.height - h_bar)
            self._pb_fg.size = (self.width * self._pb_ratio, h_bar)
        if hasattr(self, '_hyperspace'):
            self._hyperspace.pos = (self.x, self.y)
            self._hyperspace.size = self.size
        # --- Щит внизу экрана: 5 равных зелёных делений через весь низ ---
        gap = _sc(3.0)
        seg_w = (self.width - gap * 4) / 5.0
        if not hasattr(self, '_hp_segs'):
            self._hp_segs = []
            with self.canvas.after:
                for i in range(5):
                    seg_x = self.x + i * (seg_w + gap)
                    Color(0.15, 0.15, 0.15, 0.45)
                    bg = Rectangle(pos=(seg_x, 0.0), size=(seg_w, h_bar))
                    col = Color(0.1, 0.95, 0.35, 1.0)
                    fg = Rectangle(pos=(seg_x, 0.0), size=(seg_w, h_bar))
                    self._hp_segs.append([bg, col, fg])
        else:
            for i, (bg, col, fg) in enumerate(self._hp_segs):
                seg_x = self.x + i * (seg_w + gap)
                bg.pos = (seg_x, 0.0)
                bg.size = (seg_w, h_bar)
                fg.pos = (seg_x, 0.0)
                fg.size = (seg_w, h_bar)
        # скрыть комбо-бар и деления щита в витрине эффектов / когда трек не запущен
        if self.state in ('effects', 'finishing', 'ended') or not getattr(self, 'active', False):
            self._bar_w.opacity = 0.0
            if hasattr(self, '_pb_bg'):
                self._pb_bg.size = (0.0, 0.0)
                self._pb_fg.size = (0.0, 0.0)
            for bg, col, fg in self._hp_segs:
                bg.size = (0.0, 0.0)
                fg.size = (0.0, 0.0)
        self._hp_seg_w = seg_w
        self._hp_h_bar = h_bar
        self._update_hp_bar()

    def _layout_gear(self, *_a):
        """Шестерёнка паузы справа сверху."""
        pad = _sc(20)
        self._gear.pos = (self.width - self._gear.width - pad,
                          self.height - self._gear.height - pad)
        self._draw_gear()

    def _draw_gear(self):
        """Нарисовать шестерёнку (8 зубцов) на canvas.after."""
        for ins in self._gear_drawings:
            self.canvas.after.remove(ins)
        self._gear_drawings.clear()

        cx = self.width - _sc(36)
        cy = self.height - _sc(36)
        R_out = _sc(16.0)
        R_in = _sc(11.8)
        r_hole = _sc(6.6)
        step = math.pi / 4
        base_r = R_in - _sc(0.6)
        base_w = 0.44 * step
        tip_w = 0.34 * step

        instructions = []
        with self.canvas.after:
            c = Color(*COL_NEON_SUBTLE)
            instructions.append(c)
            ring = Line(circle=(cx, cy, (R_in + r_hole) * 0.5),
                        width=(R_in - r_hole) * 0.5, cap='none')
            instructions.append(ring)
            for k in range(8):
                a = k * step
                hb = base_w * 0.5
                ht = tip_w * 0.5
                bx1 = cx + base_r * math.cos(a - hb)
                by1 = cy + base_r * math.sin(a - hb)
                bx2 = cx + base_r * math.cos(a + hb)
                by2 = cy + base_r * math.sin(a + hb)
                tx1 = cx + R_out * math.cos(a - ht)
                ty1 = cy + R_out * math.sin(a - ht)
                tx2 = cx + R_out * math.cos(a + ht)
                ty2 = cy + R_out * math.sin(a + ht)
                q = Quad(points=[bx1, by1, bx2, by2, tx2, ty2, tx1, ty1])
                instructions.append(q)
        self._gear_drawings = instructions

    def _update_gear_visibility(self):
        """Показать/скрыть шестерёнку в зависимости от состояния игры."""
        if self.state == 'playing':
            self._draw_gear()
        else:
            for ins in self._gear_drawings:
                self.canvas.after.remove(ins)
            self._gear_drawings.clear()

    def _gear_hit(self, touch):
        """Попытка нажатия на шестерёнку паузы."""
        if self.state != 'playing':
            return False
        g = self._gear
        pad = _sc(48)
        if abs(touch.x - g.center_x) <= pad and abs(touch.y - g.center_y) <= pad:
            self.toggle_pause()
            return True
        return False

    def _finish(self):
        """Финиш: общий счёт на весь экран + фанфары."""
        self._build_end_panel(finish_transform=False)

    def _finish_to_track_select(self):
        """Выйти из игры в меню выбора уровня (tracks) через приложение."""
        from kivy.app import App
        app = App.get_running_app()
        if hasattr(app, '_finish_to_track_select'):
            app._finish_to_track_select()

    def _build_end_panel(self, finish_transform=False):
        """Создать финальную панель со статистикой в конце уровня."""
        if getattr(self, '_end_lbls', None):
            return
        self._stop_sound()
        self._clear_float()
        self._bar = 0.0
        self._bar_w.set_value(0.0, color=PERFECT_RGB)
        cx, cy = self.width * 0.5, self.height * 0.5
        d = min(self.width, self.height) * 0.74
        r = d * 0.5

        self._end_root = FloatLayout(size=self.size, pos=self.pos)
        self.add_widget(self._end_root)

        if finish_transform:
            with self._end_root.canvas.before:
                PushMatrix()
                self._finish_rot = Rotate(angle=-360.0, origin=(cx, cy))
                self._finish_scl = Scale(x=0.0, y=0.0, z=0.0, origin=(cx, cy))
            with self._end_root.canvas.after:
                PopMatrix()

        # --- неоновый медальон под текущую сложность -----------------------
        diff = getattr(self, 'difficulty', 'easy')
        DIFF_BORDER = {
            'easy':   (0.15, 0.85, 1.00, 0.90),
            'medium': (1.00, 0.85, 0.15, 0.92),
            'hard':   (1.00, 0.22, 0.25, 0.92),
        }
        DIFF_BG = {
            'easy':   (0.04, 0.08, 0.14, 0.88),
            'medium': (0.14, 0.11, 0.03, 0.88),
            'hard':   (0.15, 0.04, 0.05, 0.88),
        }
        border_rgba = DIFF_BORDER.get(diff, DIFF_BORDER['easy'])
        bg_rgba = DIFF_BG.get(diff, DIFF_BG['easy'])

        def _redraw_end_circle(*args):
            """Перерисовать круг медальона под актуальный pos/size корня."""
            for ins in getattr(self, '_end_circle_ins', []):
                try:
                    self._end_root.canvas.before.remove(ins)
                except Exception:  # noqa: BLE001
                    pass
            self._end_circle_ins = []
            w = float(self._end_root.width)
            h = float(self._end_root.height)
            d = min(w, h) * 0.74
            r = d * 0.5
            ccx, ccy = w * 0.5, h * 0.5
            with self._end_root.canvas.before:
                c_bg = Color(*bg_rgba)
                ellipse = Ellipse(pos=(ccx - r, ccy - r), size=(d, d))
                c_glow = Color(border_rgba[0], border_rgba[1], border_rgba[2], 0.25)
                glow = Line(circle=(ccx, ccy, r + _sc(2)), width=_sc(4.0))
                c_ring = Color(*border_rgba)
                ring = Line(circle=(ccx, ccy, r), width=_sc(2.2))
            self._end_circle_ins = [c_bg, ellipse, c_glow, glow, c_ring, ring]

        self._end_root.bind(pos=_redraw_end_circle, size=_redraw_end_circle)
        _redraw_end_circle()

        def _mk(text, dy, font_size, rgba):
            lbl = Label(
                text=text,
                font_size=font_size,
                bold=True,
                italic=True,
                color=rgba,
                size_hint=(None, None),
            )
            lbl.texture_update()

            def _center(*_a):
                lbl.size = lbl.texture_size
                lbl.pos = (cx - lbl.texture_size[0] * 0.5, cy + dy)

            lbl.bind(texture_size=_center)
            _center()
            self._end_root.add_widget(lbl)
            self._end_lbls.append(lbl)
            return lbl

        # --- статистика трека до/после забега ------------------------------
        track_key = (self.map_name or (getattr(self.track, 'map_name', '')
                                       if getattr(self, 'track', None) else '')).strip().lower().replace('-', '_')
        if not track_key and getattr(self, 'track', None):
            track_key = (getattr(self.track, 'title', '') or '').strip().lower().replace('-', '_')
        progress = getattr(self, 'progress', None)
        stats = progress.get_track_stats(track_key, diff) if progress is not None else {}
        best_score = int(stats.get('best_score', 0))

        diff_label = {'easy': 'ЛЁГКАЯ', 'medium': 'СРЕДНЯЯ', 'hard': 'СЛОЖНАЯ'}.get(
            diff, 'ЛЁГКАЯ')
        track_title = getattr(self.track, 'title', self.map_name or '')

        total_notes = len(getattr(self, 'level_notes', None) or [])
        nhit = int(getattr(self, '_nhit', 0))
        nmiss = int(getattr(self, '_nmiss', 0))
        quality_pct = int(round(100.0 * nhit / max(1, total_notes, nhit + nmiss)))

        if getattr(self, '_is_new_record', False):
            record_text = '★ НОВЫЙ РЕКОРД!'
            record_rgb = (1.0, 0.85, 0.15, 1.0)
        else:
            record_text = 'Рекорд: %d' % max(best_score, self._score)
            record_rgb = (0.75, 0.88, 1.0, 0.95)

        # --- размещение строго внутри круга (центр cx, cy, радиус r) --------
        _mk('УРОВЕНЬ ПРОЙДЕН!', r * 0.62, _sc(22), border_rgba)
        _mk('%s • %s' % (track_title.upper(), diff_label), r * 0.44, _sc(16), (0.75, 0.88, 1.0, 0.90))
        _mk('%d ОЧКОВ' % self._score, r * 0.22, _sc(42), (1.0, 1.0, 1.0, 1.0))
        _mk(record_text, r * 0.04, _sc(17), record_rgb)
        if quality_pct >= 100:
            if diff == 'easy':
                _mk('ОТКРЫТА СРЕДНЯЯ СЛОЖНОСТЬ!', -r * 0.08, _sc(15), (1.0, 0.88, 0.25, 1.0))
            elif diff == 'medium':
                _mk('ОТКРЫТА СЛОЖНАЯ СЛОЖНОСТЬ!', -r * 0.08, _sc(15), (1.0, 0.88, 0.25, 1.0))
        _mk('Качество: %d%%   •   Макс. комбо: x%d' % (quality_pct, self._best_combo), -r * 0.22, _sc(17), (0.85, 0.93, 1.0, 0.95))
        _mk('Срезано: %d   •   Пропущено: %d' % (nhit, nmiss), -r * 0.34, _sc(17), (0.85, 0.93, 1.0, 0.95))

        self._end_buttons = []
        btn_w = _sc(230.0)
        btn_h = _sc(30.0)
        spacing = _sc(2.0)

        btn_box = BoxLayout(
            orientation='vertical',
            spacing=spacing,
            size_hint=(None, None),
            size=(btn_w, btn_h * 3 + spacing * 2),
        )
        btn_box.pos = (cx - btn_w * 0.5, cy - r * 0.84)

        btn_repeat = PauseMenuItem(self, 'Повторить', lambda *a: self.reset(),
                                   size=(btn_w, btn_h), size_hint=(None, None))
        btn_box.add_widget(btn_repeat)
        self._end_buttons.append(btn_repeat)
        btn_tracks = PauseMenuItem(self, 'Выбор уровня',
                                   lambda *a: self._finish_to_track_select(),
                                   size=(btn_w, btn_h), size_hint=(None, None))
        btn_box.add_widget(btn_tracks)
        self._end_buttons.append(btn_tracks)
        btn_menu = PauseMenuItem(self, 'В главное меню',
                                 lambda *a: self._pause_to_main_menu(),
                                 size=(btn_w, btn_h), size_hint=(None, None))
        btn_box.add_widget(btn_menu)
        self._end_buttons.append(btn_menu)

        self._end_root.add_widget(btn_box)
        print('[END] Очки в конце: %d срезов с cut | Лучшая серия x%d | Срезано: %d | '
              'miss: %d' % (self._score, self._best_combo,
                            int(self._score // SCORE_PER_CUT), self._nmiss))

    def _trigger_game_over(self):
        """Поражение: стоп музыки, очистка сфер, экран поражения (2 пункта)."""
        self._close_all_menus()
        self._stop_sound()
        for s in list(self._active):
            self._remove(s)
        self._active.clear()
        self.state = 'gameover'
        self._update_gear_visibility()
        # Убрать обычное меню паузы, если оно вдруг открыто
        pm = getattr(self, '_pause_menu', None)
        if pm is not None and pm.parent is not None:
            try:
                self.remove_widget(pm)
            except Exception:
                pass
        self._pause_menu = None
        # Меню поражения: только «Повторить» и «Главное меню»
        self._game_over_menu = PauseMenu(
            on_resume=self.reset,
            on_main_menu=self._pause_to_main_menu,
            game_over=True,
        )
        self.add_widget(self._game_over_menu)

    def _close_all_menus(self):
        """Закрыть и удалить все окна паузы/поражения, сбросить таймеры смерти."""
        Clock.unschedule(self._death_delayed)
        Clock.unschedule(self._auto_restart_attempt)
        for ch in list(self.children):
            if isinstance(ch, PauseMenu):
                self.remove_widget(ch)
        self._game_over_menu = None
        self._pause_menu = None

    def _start_finish_sequence(self):
        """Запустить последовательность финиша (чёрная дыра + панель со счётом)."""
        if self.state in ('finishing', 'ended'):
            return
        if hasattr(self, '_record_run_stats'):
            self._record_run_stats(completed=True)
        self.state = 'finishing'
        self._finish_t = 10.0
        self._finish_effect._timer = 10.0
        self._finish_sfx_played = False
        self._finish_bh_layer_played = False
        self._update_gear_visibility()
        self.note_pointer = len(self.level_notes)
        for s in list(self._active):
            self._remove(s)
        self._active.clear()
        if self._finish_effect is None:
            self._finish_effect = FinishBlackHoleEffect(
                size=Window.size, pos=(0, 0))
            self.add_widget(self._finish_effect,
                            index=max(0, len(self.children) - 1))
        self._finish_t = 10.0
        self._finish_effect._timer = 10.0
        self._finish_effect.canvas['u_effect_timer'] = 10.0
        self._finish_effect.canvas.ask_update()

        self._layout_bar()
        self._update_hp_bar()
        _sdir = os.path.dirname(os.path.abspath(__file__))
        _snd_paths = [os.path.join(_sdir, 'sfx', 'VzryvBH.mp3'),
                      os.path.join(_sdir, 'sfx', 'VzryvBH.mp3')]
        if platform != 'android':
            from audio_engine import play_sfx_pc
            for _p in _snd_paths:
                if os.path.exists(_p):
                    play_sfx_pc(_p, getattr(self, 'volume', 1.0))
                    break
        else:
            from kivy.core.audio import SoundLoader
            for _p in _snd_paths:
                if os.path.exists(_p):
                    _snd = SoundLoader.load(_p)
                    if _snd is not None:
                        _snd.volume = getattr(self, 'volume', 1.0)
                        _snd.play()
                        break

        if hasattr(self, '_hyperspace'):
            Animation(opacity=0.0, duration=0.5).start(self._hyperspace)

    def _start_finish_panel_animation(self, duration=0.85):
        """Анимация панели финиша: вращение -360° -> 0°, масштаб 0 -> 1."""
        Animation(angle=0.0, duration=duration).start(self._finish_rot)
        Animation(x=1.0, y=1.0, z=1.0, duration=duration).start(self._finish_scl)

    def _complete_finish_sequence(self):
        """Завершить последовательность финиша: сбросить угол/масштаб, state = 'ended'."""
        if self._finish_rot is not None:
            self._finish_rot.angle = 0.0
        if self._finish_scl is not None:
            self._finish_scl.x = self._finish_scl.y = self._finish_scl.z = 1.0
        self._finish_t = 0.0
        self.state = 'ended'
        self._build_end_panel(finish_transform=False)
        if getattr(self, '_end_root', None) is not None:
            self.remove_widget(self._end_root)
            self.add_widget(self._end_root)
        if getattr(self, '_end_root', None) is not None:
            self._end_root.disabled = False
            Animation(opacity=1.0, duration=0.25).start(self._end_root)

    def _clear_float(self):
        """Удалить все плавающие текстовые метки (кроме основного счёта)."""
        for lbl in list(self.children):
            if isinstance(lbl, BevelLabel) and lbl is not self._score_lbl:
                self.remove_widget(lbl)
        self._mult_lbl = None

    def _clear_end(self):
        """Очистить экран финиша (метки, кнопки, эффекты, холст)."""
        self._finish_sfx_played = False
        _bh = getattr(self, '_finish_bh_snd', None)
        if _bh is not None:
            try:
                _bh.stop()
            except Exception:  # noqa: BLE001
                pass
        for lbl in getattr(self, '_end_lbls', None) or []:
            if lbl.parent is not None:
                lbl.parent.remove_widget(lbl)
        self._end_lbls = []
        self._end_buttons = []
        if self._end_root is not None and self._end_root.parent is not None:
            try:
                self.remove_widget(self._end_root)
            except Exception:
                pass
        self._end_root = None
        self._finish_rot = None
        self._finish_scl = None
        if self._finish_effect is not None:
            try:
                Clock.unschedule(self._finish_effect._update)
            except Exception:
                pass
            try:
                self.remove_widget(self._finish_effect)
            except Exception:
                pass
        self._finish_effect = None
        for ins in getattr(self, '_end_canvas', None) or []:
            if ins in self.canvas.children:
                self.canvas.remove(ins)
        self._end_canvas = []
        self._end_score_lbl = None

    def _update_hud(self):
        """Обновить элементы HUD (видимость шестерёнки и т.п.)."""
        self._update_gear_visibility()
        self._update_hp_bar()

    def _update_hp_bar(self):
        """Обновить заполнение 5 делений щита по self.hp / self.max_hp."""
        if not hasattr(self, '_hp_segs'):
            return
        # скрыть деления щита в витрине эффектов / когда трек не запущен
        if self.state in ('effects', 'finishing', 'ended') or not getattr(self, 'active', False):
            for bg, col, fg in self._hp_segs:
                bg.size = (0.0, 0.0)
                fg.size = (0.0, 0.0)
            return
        ratio = max(0.0, min(1.0,
                             float(getattr(self, 'hp', 100.0))
                             / float(getattr(self, 'max_hp', 100.0))))
        total = ratio * 5.0
        red_zone = ratio <= 0.2
        for i, (bg, col, fg) in enumerate(self._hp_segs):
            fill = max(0.0, min(1.0, total - i))
            fg.size = (self._hp_seg_w * fill, self._hp_h_bar)
            if fill > 0.0:
                if red_zone and i == 0:
                    col.rgba = (1.0, 0.2, 0.2, 1.0)
                else:
                    col.rgba = (0.1, 0.95, 0.35, 1.0)