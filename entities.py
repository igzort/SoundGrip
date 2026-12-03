# -*- coding: utf-8 -*-
"""soundgrip.entities — figure/geometry helpers и FlySphere, перенесённые из констант."""

import math
import random

from kivy.uix.widget import Widget

from effects import (
    SHAPE_CUBE_WIRE,
    SHAPE_GENESIS_STAR,
    SHAPE_WATER,
    STAR_CUSTOM,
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


def _sstep(x):
    """Smoothstep 0..1 -- плавный (без рывков) разгон фаз и плотности."""
    x = max(0.0, min(1.0, float(x)))
    return x * x * (3.0 - 2.0 * x)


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
                 **kw):
        super().__init__(**kw)
        self._scale_mult = float(scale_mult)
        self._path_fn = path_fn
        self._depth_scale = bool(depth_scale)
        self._max_life = float(max_life) if max_life is not None else None
        self._pin = tuple(pin) if pin is not None else None
        self._pin_sliceable = bool(pin_sliceable)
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
        t = now - self.hit_time
        g = self.g_up if t <= 0.0 else self.g_down
        return (self.ax + self.vx * t,
                self.ay - self.fall_v0 * t - 0.5 * g * t * t)

    def update_pos(self, now):
        """Обновить self.x, self.y на момент now."""
        self.x, self.y = self.pos_at(now)

    def radius_at(self, now):
        """Текущий радиус сферы (рост от 30% до 100% за rise)."""
        grow = min(1.0, max(0.0,
                            (now - self._born) / max(self.rise, 0.05)))
        if self._path_fn is not None and not self._depth_scale:
            # Потоковые сферы со сторон экрана — сразу 100% размера;
            # плавный рост от 0.06 остаётся только для depth_scale (центр).
            return SPHERE_R * self._scale_mult
        if self._depth_scale:
            grow = min(1.0, max(0.0,
                                (now - self._born) / max(self.hit_time - self._born, 0.05)))
            return SPHERE_R * (0.06 + 0.94 * grow) * self._scale_mult
        return SPHERE_R * (0.30 + 0.70 * grow) * self._scale_mult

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
        if self._custom_rgb:
            return (self.x, self.y, r, STAR_CUSTOM, fade,
                    SHAPE_GENESIS_STAR, 0.0, self.rgb)
        return (self.x, self.y, r, self.star_type, fade,
                SHAPE_GENESIS_STAR, 0.0, None)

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