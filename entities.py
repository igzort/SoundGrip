# -*- coding: utf-8 -*-
"""soundgrip.entities — figure/geometry helpers и FlySphere, перенесённые из констант."""

import math
import random

from kivy.core.window import Window
from kivy.utils import platform

from kivy.uix.widget import Widget
from kivy.graphics import Color, Ellipse, Line, Triangle, PushMatrix, PopMatrix, Rotate, Rectangle
from kivy.graphics.texture import Texture

from effects import (
    SHAPE_CUBE_WIRE,
    SHAPE_GENESIS_STAR,
    SHAPE_WATER,
    STAR_CUSTOM,
    STAR_NEUTRON,
    WATER,
)

from constants import (
    _sc,
    CUBE_EVERY,
    CUBE_GRIDS,
    CUBE_TILT,
    CULL_MARGIN,
    COLOR_BOUNDS,
    COLOR_POOLS,
    FIGURES,
    SPHERE_R,
    STAR_DIE_T,
    STAR_RGB,
    TOSS_G,
    TOSS_G_DOWN,
    TOSS_LAUNCH_Y,
    WATER_EVERY,
)


# --- Нейтронная звезда: стилистика и параметры полёта ----------------------
NEUTRON_RGB = (0.72, 0.18, 1.0)      # фиолетовый неон тела (по референсу)
NEUTRON_SPIN_DEG = 50.0              # вращение вокруг центра, град/с
# 6 прямых направлений (единичные векторы): вниз, вверх, влево, вправо и
# две диагонали (по одной на каждую из двух диагональных линий «туда-обратно»).
NEUTRON_DIRS = (
    (0.0, -1.0),
    (0.0, 1.0),
    (-1.0, 0.0),
    (1.0, 0.0),
    (-1.0 / math.sqrt(2.0), -1.0 / math.sqrt(2.0)),
    (1.0 / math.sqrt(2.0), 1.0 / math.sqrt(2.0)),
)


# --- Нейтронная звезда: визуал (собственный canvas-слой поверх шейдера) ---
NEUTRON_BODY_RGB = (0.68, 0.18, 0.96)   # насыщенный розово-фиолетовый цвет тела
NEUTRON_CORE_RGB = (0.90, 0.45, 1.0)    # яркий розово-сиреневый центр (ядро)
NEUTRON_CORE_ALPHA = 0.65               # базовая альфа ядра
NEUTRON_CORE_RADIUS = 0.45              # радиус ядра в долях R
NEUTRON_RIM_RGB = (1.0, 1.0, 1.0)       # яркий белый ободок по краю сферы
NEUTRON_RIM_ALPHA = 0.98                # альфа ободка
NEUTRON_RIM_WIDTH = 2.0                 # толщина ободка, px
# Внешнее белое свечение: (цвет, базовая альфа, радиус в долях R)
NEUTRON_GLOW_LAYERS = (
    ((1.0, 0.95, 1.0), 0.14, 1.38),   # внешний широкий мягкий ореол
    ((1.0, 1.0, 1.0), 0.28, 1.16),    # средний белый ореол
    ((1.0, 1.0, 1.0), 0.55, 1.05),    # плотное яркое свечение у границы
)
# Искры внутри сферы (вытянутые белые штрихи вместо точек)
NEUTRON_SPARK_COUNT = 60              # количество искр
NEUTRON_SPARK_RMIN = 0.12             # мин. радиус в долях R
NEUTRON_SPARK_RMAX = 0.92             # макс. радиус в долях R
NEUTRON_SPARK_LEN_MIN = 2.5           # мин. длина штриха, px
NEUTRON_SPARK_LEN_MAX = 5.5           # макс. длина штриха, px
NEUTRON_SPARK_WIDTH_MIN = 1.1         # мин. толщина штриха, px
NEUTRON_SPARK_WIDTH_MAX = 1.7         # макс. толщина штриха, px
NEUTRON_SPARK_ALPHA_MIN = 0.65        # мин. альфа штриха
NEUTRON_SPARK_ALPHA_MAX = 1.0         # макс. альфа штриха
NEUTRON_SPARK_TILT = 0.35             # случайное отклонение от касания, рад


def _sstep(x):
    """Smoothstep 0..1 -- плавный (без рывков) разгон фаз и плотности."""
    x = max(0.0, min(1.0, float(x)))
    return x * x * (3.0 - 2.0 * x)


_neutron_tex = None


def _get_neutron_texture():
    """Процедурная RGBA-текстура нейтронной звезды 160x160 (кешируется)."""
    global _neutron_tex
    if _neutron_tex is not None:
        return _neutron_tex

    w = h = 160
    cx = cy = 80.0
    R_tex = 48.0

    # Зернистая псевдослучайная таблица (фиксированная, текстура статична).
    rng = random.Random(12345)
    grain = [[rng.random() for _ in range(w)] for _ in range(h)]

    data = bytearray(w * h * 4)
    for y in range(h):
        for x in range(w):
            dx = x - cx
            dy = y - cy
            d = math.hypot(dx, dy)
            u = d / R_tex
            idx = (y * w + x) * 4

            if u > 1.0:
                # Внешний неоновый glow без жёсткой кромки.
                glow = math.exp(-((u - 1.0) * 3.8) ** 2)
                edge_t = max(0.0, min(1.0, (u - 1.0) / 0.06))
                r = 0.82 * (1.0 - edge_t) + 1.0 * edge_t
                g = 0.35 * (1.0 - edge_t) + 0.95 * edge_t
                b = 1.0
                a = glow * 0.85
            else:
                # Внутри: плотная кипящая плазма (интерференции + зерно).
                n1 = math.sin(x * 0.25 + y * 0.08)
                n2 = math.cos(x * 0.17 - y * 0.22)
                n3 = math.sin((x + y) * 0.12 + (x - y) * 0.19)
                plasma = (n1 + n2 + n3) / 3.0

                # Мелкие яркие граналы на вершинах интерференции.
                gran = max(0.0, plasma)
                gran = gran * gran * gran

                # Фон: неоново-фиолетовый; граналы — бело-сиреневые.
                base_r, base_g, base_b = 0.68, 0.16, 0.95
                crest_r, crest_g, crest_b = 1.0, 0.96, 1.0
                r = base_r + gran * (crest_r - base_r)
                g = base_g + gran * (crest_g - base_g)
                b = base_b + gran * (crest_b - base_b)

                # Сферический объём: подсветка края диска (атмосфера).
                if u > 0.85:
                    limb = _sstep((u - 0.85) / 0.15) ** 0.7
                    r = r * (1.0 - limb) + 1.0 * limb
                    g = g * (1.0 - limb) + 0.85 * limb
                    b = b * (1.0 - limb) + 1.0 * limb

                # Центр чуть глубже по насыщенности.
                centre = 1.0 - (1.0 - u) * 0.15
                r *= centre
                g *= centre
                b *= centre

                # Мелкая зернистая текстура плазмы.
                gr = grain[y][x]
                r += (gr - 0.5) * 0.10
                g += (gr - 0.5) * 0.10
                b += (gr - 0.5) * 0.05

                r = max(0.0, min(1.0, r))
                g = max(0.0, min(1.0, g))
                b = max(0.0, min(1.0, b))
                a = 0.95

            data[idx] = int(r * 255)
            data[idx + 1] = int(g * 255)
            data[idx + 2] = int(b * 255)
            data[idx + 3] = int(a * 255)

    tex = Texture.create(size=(w, h), colorfmt='rgba')
    tex.blit_buffer(bytes(data), colorfmt='rgba', bufferfmt='ubyte')
    tex.mag_filter = 'linear'
    tex.min_filter = 'linear'
    tex.wrap = 'clamp_to_edge'
    _neutron_tex = tex
    return tex


def pick_figure(idx, force=None, active=None):
    """Рандом фигуры под бит: CUBE_EVERY- kadar, WATER_EVERY-kadar, Genesis.
    force — заданное значение (строка). active — набор разрешённых имён.
    """
    if force is not None:
        return force
    if active:
        pool = [a for a in ('star', 'cube', 'water') if a in active]
        if not pool:
            return 'star'
        return pool[idx % len(pool)]
    if idx % CUBE_EVERY == 0:
        return 'cube'
    if idx % WATER_EVERY == 0:
        return 'water'
    return 'star'


def roll_cube_grid():
    """Рандом размера решётки куба: CUBE_GRIDS — (размер, шанс)."""
    r = random.random()
    acc = 0.0
    for size, chance in CUBE_GRIDS:
        acc += chance
        if r < acc:
            return size
    return CUBE_GRIDS[-1][0]     # fallback: последняя решётка


def figure_rgb(figure, t_sec):
    """Цвет фигуры по стадии (COLOR_SCHEDULE / COLOR_BOUNDS / COLOR_POOLS)."""
    stages = FIGURES.get(figure, FIGURES['star'])
    t = max(0.0, float(t_sec))
    idx = 0
    for bound in COLOR_BOUNDS:
        if t < bound:
            break
        idx += 1
    if idx >= len(stages):
        # Финальная стадия: случайный цвет из пула фигуры.
        pool = COLOR_POOLS.get(figure) or COLOR_POOLS['star']
        return tuple(pool[random.randrange(len(pool))])
    return tuple(stages[idx])


def _sphere_rgb(sphere):
    """Цвет сферы — просто её атрибут rgb."""
    return sphere.rgb


def _seg_circle_dist(ax, ay, bx, by, cx, cy):
    """Расстояние от точки C до отрезка AB."""
    abx, aby = bx - ax, by - ay
    acx, acy = cx - ax, cy - ay
    ab2 = abx * abx + aby * aby
    if ab2 <= 1e-9:
        return math.hypot(acx, acy)
    t = (acx * abx + acy * aby) / ab2
    t = max(0.0, min(1.0, t))
    return math.hypot(acx - abx * t, acy - aby * t)


class FlySphere(Widget):
    """Сфера-нота. Три направления подачи (динамический разгон по песне):

    'bottom' -- старт ниже экрана, полёт вверх (как в Fruit Ninja);
    'side'   -- боковой дуговой полёт;
    'top'    -- старт сверху, падение вниз.
    """

    # Тип звезды (space_effect4): kick=жёлтый, snare=бирюзовый, onset=кастомный.
    STAR_TYPE = {'kick': 1.0, 'snare': 0.0, 'onset': 5.0}

    def __init__(self, ax, ay, vx, rise, hit_time, kind='kick',
                 star_type=None, screen_w=0.0, screen_h=0.0,
                 mode='side', launch_y=TOSS_LAUNCH_Y, figure='star',
                 g_up=TOSS_G, g_down=TOSS_G_DOWN, rgb=None, pin=None,
                 pin_sliceable=False,
                 scale_mult=1.0,
                 path_fn=None, depth_scale=False, max_life=None,
                 is_neutron=False, neutron_dir=None, neutron_speed=0.0,
                 is_red_dwarf=False,
                 **kw):
        super().__init__(**kw)
        self._scale_mult = float(scale_mult)
        self._path_fn = path_fn
        self._depth_scale = bool(depth_scale)
        self._max_life = float(max_life) if max_life is not None else None
        self._pin = tuple(pin) if pin is not None else None
        self._pin_sliceable = bool(pin_sliceable)
        self.is_neutron = bool(is_neutron)
        self.is_red_dwarf = bool(is_red_dwarf)
        self._n_dir = (0.0, 0.0)     # единичный вектор прямолинейного полёта
        self._n_speed = 0.0          # скорость полёта, пикселей/с
        self._n_spin = 0.0           # угловая скорость вращения, рад/с
        if self.is_neutron:
            nx, ny = neutron_dir if neutron_dir is not None else random.choice(NEUTRON_DIRS)
            self._n_dir = (float(nx), float(ny))
            self._n_speed = float(neutron_speed)
            self._n_spin = random.choice((-1.0, 1.0)) * math.radians(NEUTRON_SPIN_DEG)
            self._n_angle = 0.0           # текущий угол вращения тела, радианы
            self._n_sparks = []           # (r_frac, base_angle, tilt, length, width, alpha)
            for _ in range(NEUTRON_SPARK_COUNT):
                r_frac = NEUTRON_SPARK_RMIN + random.random() * \
                    (NEUTRON_SPARK_RMAX - NEUTRON_SPARK_RMIN)
                base_angle = random.random() * 2.0 * math.pi
                tilt = random.uniform(-NEUTRON_SPARK_TILT, NEUTRON_SPARK_TILT)
                length = NEUTRON_SPARK_LEN_MIN + random.random() * \
                    (NEUTRON_SPARK_LEN_MAX - NEUTRON_SPARK_LEN_MIN)
                width = NEUTRON_SPARK_WIDTH_MIN + random.random() * \
                    (NEUTRON_SPARK_WIDTH_MAX - NEUTRON_SPARK_WIDTH_MIN)
                alpha = NEUTRON_SPARK_ALPHA_MIN + random.random() * \
                    (NEUTRON_SPARK_ALPHA_MAX - NEUTRON_SPARK_ALPHA_MIN)
                self._n_sparks.append((r_frac, base_angle, tilt, length, width, alpha))
            self.size_hint = (None, None)  # размер/позицию управляем вручную под canvas-слой
            self._n_canvas_ready = False
            self._n_init_canvas()
        self.ax, self.ay = float(ax), float(ay)
        self.vx = float(vx)
        self.rise = float(rise)
        self.mode = mode
        self.launch_y = float(launch_y)
        self.g_up = float(g_up)
        self.g_down = float(g_down)
        self.fall_v0 = self.g_up * self.rise if mode == 'top' else 0.0
        self.screen_w, self.screen_h = float(screen_w), float(screen_h)
        self.hit_time = float(hit_time)
        self.kind = kind
        self.star_type = (star_type if star_type is not None
                          else self.STAR_TYPE.get(kind, 2.0))
        self.figure = figure if figure in ('cube', 'water') else 'star'
        self.grid = roll_cube_grid() if self.figure == 'cube' else 0
        self._yaw0 = random.uniform(0.0, 2.0 * math.pi)
        self._yaw_v = random.choice((-1.0, 1.0)) * random.uniform(1.1, 2.3)
        self._pitch_v = random.choice((-1.0, 1.0)) * random.uniform(1.0, 2.2)
        self._pitch_amp = random.uniform(0.22, 0.50)
        if self.figure == 'water':
            self.rgb = WATER
            self._phase = random.uniform(0.0, 2.0 * math.pi)
        else:
            self.rgb = STAR_RGB.get(round(self.star_type),
                                    (1.0, 0.72, 0.30))
            self._phase = 0.0
        self._custom_rgb = rgb is not None
        if self._custom_rgb:
            self.rgb = tuple(rgb)
        self.dead = False
        self._born = self.hit_time - self.rise
        self.died_at = None
        self.update_pos(self._born)

    def die(self, now):
        """Пометить сферу мёртвой (начать угасание)."""
        self.dead = True
        self.died_at = float(now)

    def die_done(self, now):
        """Прошёл ли достаточно времени после смерти для удаления."""
        return (self.died_at is not None
                and now - self.died_at >= STAR_DIE_T)

    def pos_at(self, now):
        """Координаты (x, y) в момент now."""
        if self._path_fn is not None:
            return self._path_fn(now)
        if self._pin is not None:
            return (self._pin[0], self._pin[1])
        if self.is_neutron:
            # Нейтронная звезда: равномерный прямолинейный полёт без
            # гравитационной дуги; ax/ay — точка рождения (за экраном).
            dt = now - self._born
            nx, ny = self._n_dir
            return (self.ax + nx * self._n_speed * dt,
                    self.ay + ny * self._n_speed * dt)
        t = now - self.hit_time
        g = self.g_up if t <= 0.0 else self.g_down
        return (self.ax + self.vx * t,
                self.ay - self.fall_v0 * t - 0.5 * g * t * t)

    def update_pos(self, now):
        """Обновить self.x, self.y на момент now."""
        self.x, self.y = self.pos_at(now)

    def radius_at(self, now):
        """Текущий радиус сферы (рост от 30% до 100% за rise)."""
        dyn_r = 22.5 * max(0.5, float(Window.height) / 600.0) * (1.5 if platform == 'android' else 1.0)
        grow = min(1.0, max(0.0,
                            (now - self._born) / max(self.rise, 0.05)))
        if self._path_fn is not None and not self._depth_scale:
            # Потоковые сферы со сторон экрана — сразу 100% размера;
            # плавный рост от 0.06 остаётся только для depth_scale (центр).
            return dyn_r * self._scale_mult
        if self._depth_scale:
            grow = min(1.0, max(0.0,
                                (now - self._born) / max(self.hit_time - self._born, 0.05)))
            return dyn_r * (0.06 + 0.94 * grow) * self._scale_mult
        return dyn_r * (0.30 + 0.70 * grow) * self._scale_mult

    def on_screen(self, now):
        """Видима ли сфера на экране (с учётом CULL_MARGIN)."""
        self.update_pos(now)
        m = CULL_MARGIN
        return (-m < self.y < self.screen_h + m
                and -m < self.x < self.screen_w + m)

    def sliceable(self, now):
        """Можно ли резать сферу в момент now."""
        if self._pin is not None and not self._pin_sliceable:
            return False
        if self.dead or now < self._born:
            return False
        if self._path_fn is not None:
            if not self.dead and now >= self._born and self.on_screen(now):
                if self._depth_scale:
                    grow = min(1.0, max(0.0,
                                        (now - self._born) / max(self.hit_time - self._born, 0.05)))
                    return grow >= 0.50
                return True
            return False
        if self._pin is not None and self._pin_sliceable:
            return now <= self.hit_time + 0.35
        return self.on_screen(now)

    def cube_yaw(self, now):
        """Угол вращения куба вокруг вертикальной оси (yaw)."""
        return (self._yaw0 + now * self._yaw_v) % (2.0 * math.pi)

    def cube_pitch(self, now):
        """Наклон куба (pitch) с учётом CUBE_TILT."""
        p = CUBE_TILT + self._pitch_amp * math.sin(now * self._pitch_v)
        return max(0.10, p)

    def star_state(self, now):
        """Кортеж для fx.set_stars(): (x, y, r_px, a1, fade, shape, a2, rgb[, grid])."""
        if self.died_at is not None:
            fade = 0.0
        else:
            t = min(1.0, max(0.0, (now - self._born) / 0.5))
            fade = t * t * (3.0 - 2.0 * t)
        r = self.radius_at(now)
        if self.figure == 'water':
            return (self.x, self.y, r, self._phase, fade,
                    SHAPE_WATER, 0.0, self.rgb)
        if self.figure == 'cube':
            return (self.x, self.y, r, self.cube_yaw(now), fade,
                    SHAPE_CUBE_WIRE, self.cube_pitch(now), self.rgb,
                    float(self.grid))
        if self.is_neutron:
            # Нейтронная звезда рендерится через общий шейдерный список stars:
            # STAR_NEUTRON = 7.0 включает ветку неоново-фиолетового тела с
            # вращающейся зернистой плазмой внутри диска (SHAPE_GENESIS_STAR,
            # effects.py). STAR_CUSTOM больше не используется.
            return (self.x, self.y, r, STAR_NEUTRON, fade,
                    SHAPE_GENESIS_STAR, 0.0, NEUTRON_RGB)
        if self._custom_rgb:
            return (self.x, self.y, r, STAR_CUSTOM, fade,
                    SHAPE_GENESIS_STAR, 0.0, self.rgb)
        return (self.x, self.y, r, self.star_type, fade,
                SHAPE_GENESIS_STAR, 0.0, None)

    # --- Нейтронная звезда: собственный canvas-слой (тело, ободок, точки, джета) ---
    def _n_init_canvas(self):
        """Создать один раз инструкции холста для нейтронной звезды."""
        if getattr(self, '_n_canvas_ready', False):
            return
        self._n_canvas_ready = True
        with self.canvas:
            self._n_color = Color(1, 1, 1, 1)
            PushMatrix()
            self._n_rot = Rotate(angle=0, origin=(0, 0))
            self._n_rect = Rectangle(
                texture=_get_neutron_texture(), size=(0, 0))
            PopMatrix()

    def draw_neutron(self, now):
        """Рендер нейтронной звезды теперь идёт через общий шейдерный список
        stars (STAR_NEUTRON, SHAPE_GENESIS_STAR в effects.py). Метод оставлен
        пустым — примитивная canvas-текстура draw_neutron больше не используется."""
        pass

    def should_remove(self, now):
        """Нужно ли удалить сферу (ушла за экран и умерла)."""
        if self._path_fn is not None:
            if self._max_life is not None and (now - self._born) > self._max_life:
                return True
            if now > self.hit_time + 0.35 and not self.on_screen(now):
                return True
        if now <= self.hit_time:
            return False
        if self._pin is not None and self._pin_sliceable and self.died_at is None:
            if now > self.hit_time + 0.35:
                return True
        if self._pin is not None:
            return False
        return not self.on_screen(now)