# -*- coding: utf-8 -*-
"""UI-виджеты игры: BevelLabel, PerfectBar, PauseMenuItem, PauseMenu.

Вынесены из main.py для модульности. Логика не изменена.
"""
import time

from kivy.animation import Animation
from kivy.app import App
from kivy.clock import Clock
from kivy.config import Config
from kivy.core.text import Label as CoreLabel
from kivy.core.window import Window
from kivy.graphics import (
    Color,
    Line,
    Mesh,
    PopMatrix,
    PushMatrix,
    Rectangle,
    RenderContext,
    RoundedRectangle,
    Scale,
    Translate,
)
from kivy.properties import ListProperty, NumericProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.slider import Slider
from kivy.uix.switch import Switch
from kivy.uix.widget import Widget
from kivy.utils import platform

from menu import COL_NEON_SUBTLE, COL_NEON_CYAN, COL_NEON_WHITE, _click_play


def _sc(v):
    base = max(1.0, Window.height / 720.0)
    if platform == 'android':
        base *= 1.5
    return v * base


# --- константы, использовавшиеся в main.py и нужные виджетами ---------------

PERFECT_TEXT_T = 1.0          # зелёная надпись висит ровно секунду
PERFECT_RGB = (0.35, 1.00, 0.55)   # зелёный неон

PERFECT_BAR_N = 5         # ячеек в полоске: по одной за каждый PERFECT
PERFECT_BAR_GAP = 0.012   # зазор между ячейками (доля длины полоски)

PAUSE_W = _sc(400.0)           # ширина плашки паузы, px (фиксированная)
PAUSE_H = _sc(430.0)           # высота плашки паузы, px (крупный заголовок + 4 кнопки)
PAUSE_BTN_H = _sc(54.0)        # высота кнопки паузы, px (size_hint_y=None)
PAUSE_BTN_GAP = _sc(16.0)      # зазор между кнопками, px


# ===================== шейдеры шейдерного неона BevelLabel ====================
BEVEL_VS = '''$HEADER$
attribute vec2 a_pos;
attribute vec2 a_uv;
attribute vec4 a_color;

varying vec2 v_uv;
varying vec4 v_color;

void main(void) {
    v_uv = a_uv;
    v_color = a_color;
    gl_Position = projection_mat * modelview_mat * vec4(a_pos, 0.0, 1.0);
}
'''

BEVEL_FS = '''$HEADER$
uniform vec3 u_neon_color;      // цвет неона (цвет последней сбитой сферы)
uniform float u_opacity;        // прозрачность всего виджета (синхронное затухание)
uniform vec2 u_texture_size;    // размер текстуры текста, px
uniform float u_glow_radius;    // радиус неонового ореола, px
uniform float u_glow_strength;  // яркость ореола

varying vec2 v_uv;
varying vec4 v_color;

void main(void) {
    vec2 px = 1.0 / u_texture_size;
    float r = u_glow_radius;

    // альфа в центре фрагмента
    vec4 tc = texture2D(texture0, v_uv);
    float a = tc.a * v_color.a;

    // выборка восьми соседей по радиусу r -> ореол за пределами глифа
    float near = (
        texture2D(texture0, v_uv + vec2(-r, -r) * px).a +
        texture2D(texture0, v_uv + vec2(0.0, -r) * px).a +
        texture2D(texture0, v_uv + vec2(r, -r) * px).a +
        texture2D(texture0, v_uv + vec2(-r, 0.0) * px).a +
        texture2D(texture0, v_uv + vec2(r, 0.0) * px).a +
        texture2D(texture0, v_uv + vec2(-r, r) * px).a +
        texture2D(texture0, v_uv + vec2(0.0, r) * px).a +
        texture2D(texture0, v_uv + vec2(r, r) * px).a
    ) / 8.0;

    if (a <= 0.0 && near <= 0.0) {
        discard;
    }

    // ядро: чисто белое внутри букв
    float core = smoothstep(0.30, 1.0, a);
    // ореол: неон вокруг текста (включая зону за пределами глифа)
    float halo = smoothstep(0.0, 0.5, near) * (1.0 - core);
    halo = max(halo, smoothstep(0.15, 0.9, a) * (1.0 - core));

    vec3 col = vec3(1.0) * core + u_neon_color * halo * u_glow_strength;
    float outA = max(a, halo * 0.5);
    gl_FragColor = vec4(col, outA) * vec4(1.0, 1.0, 1.0, u_opacity);
}
'''


class BevelLabel(Widget):
    """Шейдерный неон: белый текст как маска, неоновый ореол цвета u_neon_color.

    font_size фиксирован (по умолчанию 60) и НЕ анимируется.
    impact() бьёт через масштаб + прозрачность (scale / opacity); весь неон
    гаснет синхронно через widget.opacity -> u_opacity uniform шейдера.
    Текстура текста — белая маска (CoreLabel), цвет неона задаётся uniform
    u_neon_color (цвет последней сбитой сферы), ядро остаётся чисто белым.
    """

    scale = NumericProperty(1.0)
    font_size = NumericProperty(_sc(60.0))   # фиксированный большой кегль
    neon_color = ListProperty([1.0, 1.0, 1.0])

    def __init__(self, text='', rgb=(1.0, 1.0, 1.0), font=_sc(60),
                 bold=True, italic=True, glow=True, **kwargs):
        super().__init__(**kwargs)
        # Холст заменяем на RenderContext со своим фрагментным шейдером.
        self.canvas = RenderContext(
            vs=BEVEL_VS, fs=BEVEL_FS,
            use_parent_projection=True,
            use_parent_modelview=True,
        )
        self._text = str(text)
        self._bold = bool(bold)
        self._italic = bool(italic)
        self.font_size = float(font)    # рендер шрифта; задаётся через параметр font=
        self._mesh = None
        self._tex = None
        self._scale_instr = None
        self.neon_color = list(rgb[:3])
        self._build()
        self.bind(opacity=self._on_opacity)
        self.bind(scale=self._apply_scale)
        self.bind(neon_color=self._on_neon_color)
        self.bind(pos=self._trigger_layout, size=self._trigger_layout)

    # --- содержимое ---------------------------------------------------------
    def set_text(self, text):
        text = str(text)
        if text == self._text:
            return
        self._text = text
        self._build()

    def set_rgb(self, rgb):
        rgb = tuple(rgb[:3])
        if getattr(self, '_rgb', None) == rgb:
            return
        self._rgb = rgb
        self.neon_color = list(rgb)     # uniform u_neon_color -> шейдер

    # --- uniform-ы шейдера --------------------------------------------------
    def _on_opacity(self, _inst, value):
        self.canvas['u_opacity'] = float(value)
        self.canvas.ask_update()

    def _on_neon_color(self, _inst, value):
        self.canvas['u_neon_color'] = (
            float(value[0]), float(value[1]), float(value[2]))
        self.canvas.ask_update()

    def _apply_scale(self, *_a):
        if self._scale_instr is not None:
            self._scale_instr.x = self._scale_instr.y = float(self.scale)
            self.canvas.ask_update()

    def _trigger_layout(self, *args):
        """Пересобирает Mesh при изменении pos/size виджета."""
        self._build()

    def impact(self, _dt=0):
        """Удар: текст ВЗРЫВАЕТСЯ масштабом и затухает через opacity.

        font_size не меняется (фиксирован 60). Анимация идёт через scale
        (1.0 -> 1.45 -> 1.0) и opacity (1.0 -> 0.0), все слои гаснут
        синхронно через widget.opacity. К концу life=PERFECT_TEXT_T надпись
        полностью прозрачна и удаляется float_text()'ом.
        """
        self.scale = 1.0
        self.opacity = 1.0
        hit = Animation(scale=1.15, duration=0.08, t='out_quad')
        fade = Animation(scale=1.0, opacity=0.0,
                         duration=PERFECT_TEXT_T - 0.08, t='in_out_quad')
        (hit + fade).start(self)

    # --- построение текстуры-маски + один quad ------------------------------
    def _build(self):
        """Рендерим текст в белую текстуру-маску и собираем один quad.

        Единственный слой: белое ядро + неоновый ореол (шейдер). Цвет неона —
        u_neon_color (цвет последней сбитой сферы), ядро — чисто белый.
        """
        self.canvas.clear()
        self._scale_instr = None
        self._mesh = None
        lb = CoreLabel(text=self._text, font_size=self.font_size,
                       bold=self._bold, italic=self._italic)
        lb.refresh()
        tex = lb.texture
        self._tex = tex
        tw, th = (float(v) for v in tex.size)
        pad = max(4.0, self.font_size * 0.10)
        self.size = (tw + 2.0 * pad, th + 2.0 * pad)
        w, h = (float(v) for v in self.size)
        cx, cy = w * 0.5, h * 0.5
        verts = [
            0.0, 0.0,   0.0, 1.0,   1.0, 1.0, 1.0, 1.0,
            w,   0.0,   1.0, 1.0,   1.0, 1.0, 1.0, 1.0,
            w,   h,     1.0, 0.0,   1.0, 1.0, 1.0, 1.0,
            0.0, h,     0.0, 0.0,   1.0, 1.0, 1.0, 1.0,
        ]
        indices = [0, 1, 2, 0, 2, 3]
        fmt = [
            (b'a_pos', 2, 'float'),
            (b'a_uv', 2, 'float'),
            (b'a_color', 4, 'float'),
        ]
        with self.canvas:
            PushMatrix()
            Translate(self.x, self.y)   # привязка к реальной позиции виджета
            Translate(cx, cy)
            self._scale_instr = Scale(self.scale, self.scale, 1.0)
            Translate(-cx, -cy)
            self._mesh = Mesh(
                vertices=verts, indices=indices,
                fmt=fmt, mode='triangles',
            )
            self._mesh.texture = tex
            PopMatrix()
        self._apply_scale()
        self._on_opacity(None, self.opacity)
        self._on_neon_color(None, self.neon_color)
        self.canvas['u_texture_size'] = (tw, th)
        self.canvas['u_glow_radius'] = 4.0
        self.canvas['u_glow_strength'] = 1.3
        self.canvas.ask_update()


class PerfectBar(Widget):
    """Полоска из PERFECT_BAR_N ячеек вверху экрана -- счётчик PERFECT-ов.

    value -- заполненность 0..PERFECT_BAR_N (дробная: ячейка заполняется
    настолько, насколько может). Каждый PERFECT добавляет целую ячейку; когда
    бар полон -- включается INCREDIBLE и бар УТЕКАЕТ, показывая остаток
    усиленного режима (цвет при этом жёлтый).
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.value = 0.0
        self.fill = PERFECT_RGB
        self._track = []          # (Color, RoundedRectangle) -- пустая ячейка
        self._fill = []           # (Color, RoundedRectangle) -- заливка ячейки
        with self.canvas:
            for _i in range(PERFECT_BAR_N):
                self._track.append((Color(1, 1, 1, 0.13),
                                    RoundedRectangle(radius=[7.0, 7.0])))
                self._fill.append((Color(1, 1, 1, 0.9),
                                   RoundedRectangle(radius=[7.0, 7.0])))
        self.bind(pos=self._redraw, size=self._redraw)

    def set_value(self, value, color=None):
        self.value = min(max(float(value), 0.0), float(PERFECT_BAR_N))
        if color is not None:
            self.fill = color
        self._redraw()

    def _redraw(self, *_a):
        if self.width <= 0.0 or self.height <= 0.0:
            return
        n = PERFECT_BAR_N
        rad = self.height * 0.5      # стадион: круглые торцы у каждой ячейки
        gap = self.width * PERFECT_BAR_GAP
        cw = (self.width - gap * (n - 1)) / n
        for i in range(n):
            # value -- ЧИСЛО заполненных ячеек: каждый PERFECT = ровно одна
            frac = min(max(self.value - i, 0.0), 1.0)
            x = self.x + i * (cw + gap)
            tcol, trect = self._track[i]
            trect.radius = [rad, rad]
            trect.pos = (x, self.y)
            trect.size = (cw, self.height)
            fcol, frect = self._fill[i]
            frect.radius = [rad, rad]
            frect.pos = (x, self.y)
            frect.size = (cw * frac, self.height)
            fcol.rgba = (self.fill[0], self.fill[1], self.fill[2],
                         0.9 if frac > 0.0 else 0.0)


class PauseMenuItem(Widget):
    """Пункт меню паузы в стиле MenuItem (menu.py): текст COL_NEON_SUBTLE,
    размер _sc(20), без рамок, фона и стандартной обводки Kivy Button.
    Мгновенная вспышка при тапе + вызов колбэка.
    """

    def __init__(self, menu, text, cb, **kwargs):
        super().__init__(**kwargs)
        self._menu = menu
        self._cb = cb
        self._last_press = 0.0
        self._pressed = False
        self._flash_rects = []
        self._cb_active = False      # состояние чекбокса (Автоповтор)
        self._cb_show = False        # показывать ли неоновый квадратик
        self._cb_rects = []          # canvas-инструкции чекбокса
        self._label = Label(
            text=text,
            font_size=_sc(20),
            bold=True,
            italic=True,
            color=COL_NEON_SUBTLE,
            size_hint=(None, None),
        )
        self.add_widget(self._label)
        self.bind(pos=self._relayout, size=self._relayout)
        self._label.bind(texture_size=self._relayout)
        Clock.schedule_once(lambda _dt: self._relayout(), 0)

    def _relayout(self, *args):
        """Текст по центру пункта; размер пункта задаёт контейнер."""
        lw, lh = self._label.texture_size
        self._label.size = (lw, lh)
        self._label.pos = (
            self.x + max(0.0, (self.width - lw) / 2.0),
            self.y + max(0.0, (self.height - lh) / 2.0),
        )
        self._redraw()
        self._redraw_cb()

    def _redraw(self, *args):
        """Перерисовать неоновую вспышку с актуальными координатами текста."""
        for r in list(self._flash_rects):
            try:
                self.canvas.after.remove(r)
            except Exception:
                pass
        self._flash_rects.clear()

        if not self._pressed:
            return

        tex = self._label.texture
        if tex is None:
            return

        tw, th = tex.size
        lx, ly = self._label.pos
        offsets = ((-2, 0), (2, 0), (0, -2), (0, 2),
                   (-1, -1), (-1, 1), (1, -1), (1, 1))

        with self.canvas.after:
            Color(1.0, 1.0, 1.0, 1.0)
            for dx, dy in offsets:
                self._flash_rects.append(
                    Rectangle(texture=tex, pos=(lx + dx, ly + dy),
                              size=(tw, th))
                )
            self._flash_rects.append(
                Rectangle(texture=tex, pos=(lx, ly), size=(tw, th))
            )

    def set_cb(self, active):
        """Установить состояние чекбокса и перерисовать квадратик."""
        self._cb_active = bool(active)
        self._redraw_cb()

    def _redraw_cb(self):
        """Нарисовать неоновый чекбокс-квадрат справа от текста (стиль MenuItem)."""
        for r in list(self._cb_rects):
            try:
                self.canvas.after.remove(r)
            except Exception:
                pass
        self._cb_rects.clear()
        if not self._cb_show:
            return
        bs = _sc(22.0)
        bx = self.x + self.width - bs - _sc(14.0)
        by = self.center_y - bs * 0.5
        with self.canvas.after:
            if self._cb_active:
                Color(*COL_NEON_CYAN)
                for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2),
                               (-1, -1), (-1, 1), (1, -1), (1, -1)):
                    self._cb_rects.append(
                        Rectangle(pos=(bx + dx, by + dy), size=(bs, bs)))
                Color(*COL_NEON_WHITE)
                self._cb_rects.append(Rectangle(pos=(bx, by), size=(bs, bs)))
            else:
                Color(*COL_NEON_SUBTLE)
                self._cb_rects.append(
                    Line(points=[bx, by, bx + bs, by], width=_sc(1.5)))
                self._cb_rects.append(
                    Line(points=[bx + bs, by, bx + bs, by + bs], width=_sc(1.5)))
                self._cb_rects.append(
                    Line(points=[bx + bs, by + bs, bx, by + bs], width=_sc(1.5)))
                self._cb_rects.append(
                    Line(points=[bx, by + bs, bx, by], width=_sc(1.5)))

    def press(self):
        """Вспышка при нажатии и отложенный вызов колбэка."""
        now = time.monotonic()
        if now - self._last_press < 0.30:
            return
        self._last_press = now

        # UI-щелчок, как в главном меню (menu.py)
        _click_play(1.0)

        # Включить подсветку и перерисовать сразу с текущими координатами
        self._pressed = True
        self._label.color = (1.0, 1.0, 1.0, 1.0)
        self._label.texture_update()
        self._redraw()

        # Убрать подсветку через 0.1 с
        Clock.schedule_once(self._clear_flash, 0.1)

        # Колбэк после подсветки, как в menu.py — игрок успевает увидеть вспышку
        if self._cb is not None:
            Clock.schedule_once(lambda _dt: self._cb(), 0.10)

        if hasattr(self._menu, '_lock'):
            self._menu._lock()

    def _clear_flash(self, dt):
        """Убрать неоновую вспышку и вернуть обычное состояние."""
        self._pressed = False
        self._label.color = COL_NEON_SUBTLE
        self._label.texture_update()
        self._redraw()

    def on_touch_down(self, touch):
        if self.collide_point(touch.x, touch.y):
            self.press()
            return True
        return False


class PauseMenu(FloatLayout):
    """Пауза: ПОЛНОЭКРАННЫЙ слой затемнения rgba(0,0,0,0.65) + строго
    центральная неоновая панель (PAUSE_W×PAUSE_H, pos_hint 0.5/0.5).

    На canvas.before САМОЙ панели: глубокий полупрозрачный ЧЁРНЫЙ фон
    (0,0,0,0.55) + неоновая рамка PERFECT_RGB -- сферы на поле слегка
    просвечивают сквозь панель (эффект глубины), а чёрный не мешает
    чтению. Контент: show_main() и show_sound() (кнопка
    «НАСТРОЙКИ ЗВУКА» переключает слой поверх паузы).
    """

    def __init__(self, on_resume=None, on_settings=None, on_main_menu=None,
                 on_quit=None, on_volume_delta=None, on_volume_get=None,
                 on_volume_set=None, on_vibration_get=None,
                 on_vibration_set=None, game_over=False, **kwargs):
        super().__init__(**kwargs)
        self.on_resume = on_resume
        self.on_settings = on_settings
        self.on_main_menu = on_main_menu
        self.on_quit = on_quit
        self._game_over = bool(game_over)
        self._on_volume_delta = on_volume_delta or (lambda _d: None)
        self._on_volume_get = on_volume_get or (lambda: 0.8)
        self._on_volume_set = on_volume_set or (lambda _v: None)
        self._on_vibration_get = on_vibration_get or (lambda: True)
        self._on_vibration_set = on_vibration_set or (lambda _a: None)
        self._vol_lbl = None
        self.size_hint = (1, 1)          # ВЕСЬ экран = слой затемнения

        # --- затемнение фона: глубокий чёрный rgba(0, 0, 0, 0.65) на весь
        # экран -- игровой процесс на фоне мягко приглушается ---
        with self.canvas.before:
            Color(0, 0, 0, 0.65)
            self._dim = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._sync_dim, size=self._sync_dim)

        # --- центральная панель: фикс. размер + строго по центру экрана ---
        self._panel = BoxLayout(orientation='vertical', size_hint=(None, None),
                                size=(PAUSE_W, PAUSE_H),
                                pos_hint={'center_x': 0.5, 'center_y': 0.5},
                                padding=28, spacing=PAUSE_BTN_GAP)
        # фон панели: глубокий полупрозрачный ЧЁРНЫЙ без неоновой рамки и обводки
        with self._panel.canvas.before:
            Color(0, 0, 0, 0.55)
            self._bg_rect = RoundedRectangle(pos=self._panel.pos,
                                             size=self._panel.size,
                                             radius=[16.0, 16.0, 16.0, 16.0])
        # неоновая рамка цвета COL_NEON_SUBTLE поверх фона панели
        with self._panel.canvas.after:
            Color(*COL_NEON_SUBTLE)
            self._border = Line(rounded_rectangle=(self._panel.x, self._panel.y,
                                                   self._panel.width, self._panel.height,
                                                   _sc(14)), width=_sc(1.6))
        self._panel.bind(pos=self._sync_bg, size=self._sync_bg)
        self._items = []
        self._touch_lock_until = 0.0
        self.add_widget(self._panel)
        self.show_main()
        print('[SoundGrip] PauseMenu активна (%s): оверлей rgba(0,0,0,0.65), '
              'панель rgba(0,0,0,0.55) без неоновой рамки, пункты в стиле '
              'MenuItem (COL_NEON_SUBTLE, _sc(20))' % __file__)

    def _sync_dim(self, *_a):
        """Тёмный оверлей (0,0,0,0.65) всегда ровно по размеру экрана."""
        self._dim.pos = self.pos
        self._dim.size = self.size

    def _sync_bg(self, *_a):
        """Фон панели и неоновая рамка следуют за панелью."""
        self._bg_rect.pos = self._panel.pos
        self._bg_rect.size = self._panel.size
        self._border.rounded_rectangle = (self._panel.x, self._panel.y,
                                          self._panel.width, self._panel.height,
                                          _sc(14))

    def _lock(self):
        """Защита от сквозного/двойного нажатия на 0.30 с (как в главном меню)."""
        self._touch_lock_until = time.monotonic() + 0.30

    def _add_item(self, text, cb):
        item = PauseMenuItem(self, text, cb,
                             size_hint=(1, None), height=PAUSE_BTN_H)
        self._panel.add_widget(item)
        self._items.append(item)
        return item

    def _get_game(self):
        """Вернуть GameWidget: self.parent, если там auto_retry, иначе App.game."""
        if hasattr(self.parent, 'auto_retry'):
            return self.parent
        return getattr(App.get_running_app(), 'game', None)

    def _toggle_auto_retry(self):
        """Переключить Автоповтор: состояние + квадратик; при game_over и True — рестарт."""
        g = self._get_game()
        if g is None:
            return
        new_val = not getattr(g, 'auto_retry', False)
        g.auto_retry = new_val
        if getattr(self, '_auto_retry_item', None) is not None:
            self._auto_retry_item.set_cb(new_val)
        if self._game_over and new_val and self.on_resume is not None:
            Clock.schedule_once(lambda _dt: self.on_resume(), 0.08)

    def show_main(self):
        """Слой 1: заголовок + пункты меню (стиль MenuItem).

        В режиме поражения (game_over) показаны только «Повторить» и
        «Главное меню» — без «Продолжить», «Настройки звука» и «Выход».
        """
        self._panel.clear_widgets()
        self._items = []
        if self._game_over:
            self._panel.add_widget(Label(text='ПОРАЖЕНИЕ', size_hint=(1, None),
                                         height=_sc(64), font_size=_sc(20),
                                         bold=True, italic=True,
                                         color=COL_NEON_SUBTLE))
            self._add_item('Повторить', self.on_resume)
            self._auto_retry_item = self._add_item('Автоповтор', self._toggle_auto_retry)
            self._auto_retry_item._cb_show = True
            game = self._get_game()
            self._auto_retry_item.set_cb(getattr(game, 'auto_retry', False) if game is not None else False)
            self._add_item('Главное меню', self.on_main_menu)
        else:
            self._panel.add_widget(Label(text='ПАУЗА', size_hint=(1, None),
                                         height=_sc(64), font_size=_sc(20),
                                         bold=True, italic=True,
                                         color=COL_NEON_SUBTLE))
            self._add_item('Продолжить', self.on_resume)
            self._add_item('Настройки звука', self.on_settings)
            self._auto_retry_item = self._add_item('Автоповтор', self._toggle_auto_retry)
            self._auto_retry_item._cb_show = True
            game = self._get_game()
            self._auto_retry_item.set_cb(getattr(game, 'auto_retry', False) if game is not None else False)
            self._add_item('Главное меню', self.on_main_menu)
            self._add_item('Выход из игры', self.on_quit)

    def show_sound(self):
        """Слой 2: <Звук> поверх паузы — громкость, вибрация, Назад.

        Минималистичный стиль без рамок и стандартных Kivy Button. Ползунок
        громкости, переключатель вибрации и кнопка «Назад» работают на
        Android через касание.
        """
        self._panel.clear_widgets()
        self._items = []
        vol = max(0.0, min(1.0, float(self._on_volume_get())))

        # контент, центрированный на плашке паузы (как экран «Звук» в меню)
        content = FloatLayout(size_hint=(1, 1))

        self._vol_lbl = Label(
            text='ГРОМКОСТЬ: %d%%' % round(vol * 100),
            size_hint=(1, None), height=_sc(64),
            font_size=_sc(32), bold=True, italic=True,
            color=COL_NEON_SUBTLE,
            pos_hint={'center_x': 0.5, 'center_y': 0.72},
        )
        content.add_widget(self._vol_lbl)

        slider = Slider(
            min=0, max=1, value=vol,
            size_hint=(0.85, None), height=_sc(44),
            pos_hint={'center_x': 0.5, 'center_y': 0.63},
        )

        def _on_slider(_instance, value):
            v = max(0.0, min(1.0, float(value)))
            try:
                self._on_volume_set(v)
            except Exception:  # noqa: BLE001
                pass
            if self._vol_lbl is not None:
                self._vol_lbl.text = 'ГРОМКОСТЬ: %d%%' % round(v * 100)

        slider.bind(value=_on_slider)
        content.add_widget(slider)

        vib_enabled = bool(self._on_vibration_get())
        self._vib_lbl = Label(
            text='Вибрация: %s' % ('ON' if vib_enabled else 'OFF'),
            font_size=_sc(18), size_hint=(None, None), size=(_sc(220), _sc(28)),
            color=COL_NEON_SUBTLE,
            pos_hint={'center_x': 0.5, 'center_y': 0.50},
        )
        content.add_widget(self._vib_lbl)

        def _on_vib(_instance, active):
            try:
                self._on_vibration_set(bool(active))
            except Exception:  # noqa: BLE001
                pass
            if self._vib_lbl is not None:
                self._vib_lbl.text = 'Вибрация: %s' % ('ON' if active else 'OFF')

        vib_switch = Switch(
            active=vib_enabled,
            size_hint=(None, None), size=(_sc(66), _sc(34)),
            pos_hint={'center_x': 0.5, 'center_y': 0.42},
        )
        vib_switch.bind(active=_on_vib)
        content.add_widget(vib_switch)

        btn_back = PauseMenuItem(
            self, 'Назад', self.show_main,
            size_hint=(0.7, None), height=PAUSE_BTN_H,
            pos_hint={'center_x': 0.5, 'y': 0.10},
        )
        content.add_widget(btn_back)
        self._items.append(btn_back)

        self._panel.add_widget(content)


    def on_touch_down(self, touch):
        """Обработка касания по аналогу MenuWidget.on_touch_down (menu.py).

        1. Интерактивные дети (Slider, Switch) получают касание первыми.
        2. Пункт меню (и «Назад») срабатывает мгновенно с первого касания
           с запасом хитбокса pad = _sc(24.0) под палец; колбэк вызывается
           сразу при касании.
        3. Возвращает True, чтобы тач не проваливался сквозь слой паузы
           в игровой процесс.
        """
        if time.monotonic() < self._touch_lock_until:
            return True
        # стандартные виджеты Kivy (Slider, Switch) получают касание первыми
        if super().on_touch_down(touch):
            return True
        # любой пункт меню (и «Назад») с запасом хитбокса под палец
        pad = _sc(24.0)
        for item in self._items:
            lx, ly = item.to_widget(touch.x, touch.y)
            if -pad <= lx <= item.width + pad and -pad <= ly <= item.height + pad:
                item.press()
                return True
        # тач гасится на слое паузы, не проваливается в игру
        return True