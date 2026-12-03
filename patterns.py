# patterns.py
# -*- coding: utf-8 -*-
"""
soundgrip.patterns — генераторы трасс и паттернов спавна для SoundGrip.

Основное содержимое — класс FlowDirector: трассы сфер FlySphere для
эргономичных зон больших пальцев. Около 80% трека — короткие баллистические
вылеты под одиночные/двойные/тройные тапы, галлоп и синхронные пары L + R;
раз в 5–8 секунд включается акцент-серия (6–10 нот) параллельных/волновых
рядов или двух разделённых спиралей. Потоки левой и правой половины никогда
не смыкаются в центре и остаются строго внутри видимого экрана.

spawn_specs(hit_time, screen_w, screen_h, kind) возвращает список словарей
параметров для создания сфер FlySphere:
    {'path_fn': now -> (x, y), 'rise': float, 'max_life': float,
     'depth_scale': bool, 'tx': float, 'ty': float}
В момент now == hit_time сфера находится в точке (tx, ty) — в
эргономичной зоне большого пальца своей половины экрана.
"""

import math
import random
from typing import Any, Callable, Dict, List, Optional, Tuple

Point = Tuple[float, float]
Points = List[Point]
Generator = Callable[..., Points]


# ---------------------------------------------------------------------------
# Генераторы нормализованных фигур
# ---------------------------------------------------------------------------

def _along_polyline(vertices: List[Point], count: int) -> Points:
    """Равномерно распределяет count точек по ломаной из вершин vertices.

    Для замкнутых фигур первый vertex должен повторяться в конце списка.
    Точки идут последовательно по контуру; последний не дублирует первый.
    """
    if count <= 0:
        return []
    if count == 1 or len(vertices) < 2:
        return [vertices[0]]

    segments: List[Tuple[Point, Point, float]] = []
    total = 0.0
    for a, b in zip(vertices, vertices[1:]):
        dx = b[0] - a[0]
        dy = b[1] - a[1]
        length = math.hypot(dx, dy)
        segments.append((a, b, length))
        total += length

    if total <= 0.0:
        return [vertices[0]] * count

    points: Points = []
    for i in range(count):
        s = total * i / count
        acc = 0.0
        for a, b, length in segments:
            if length <= 0.0:
                points.append(a)
                break
            if acc + length >= s - 1e-12:
                t = (s - acc) / length if length > 0 else 0.0
                t = max(0.0, min(1.0, t))
                points.append(
                    (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                )
                break
            acc += length
        else:
            points.append(vertices[-1])
    return points


def gen_circle(count: int, direction: int = 1) -> Points:
    """Замкнутый круг.
    direction: 1 — против часовой стрелки, -1 — по часовой стрелке.
    """
    if count <= 0:
        return []
    return [
        (
            math.cos(2.0 * math.pi * direction * i / count),
            math.sin(2.0 * math.pi * direction * i / count),
        )
        for i in range(count)
    ]


def gen_triangle(count: int) -> Points:
    """Равносторонний треугольник, равномерное распределение по 3 сторонам."""
    sqrt3_2 = math.sqrt(3.0) / 2.0
    vertices: List[Point] = [
        (0.0, 1.0),
        (-sqrt3_2, -0.5),
        (sqrt3_2, -0.5),
        (0.0, 1.0),  # замыкание контура
    ]
    return _along_polyline(vertices, count)


def gen_square(count: int) -> Points:
    """Квадрат, равномерное распределение по 4 сторонам."""
    vertices: List[Point] = [
        (-1.0, -1.0),
        (1.0, -1.0),
        (1.0, 1.0),
        (-1.0, 1.0),
        (-1.0, -1.0),  # замыкание контура
    ]
    return _along_polyline(vertices, count)


def gen_diamond(count: int) -> Points:
    """Ромб, равномерное распределение по 4 диагональным сторонам."""
    vertices: List[Point] = [
        (0.0, -1.0),
        (1.0, 0.0),
        (0.0, 1.0),
        (-1.0, 0.0),
        (0.0, -1.0),  # замыкание контура
    ]
    return _along_polyline(vertices, count)


def gen_zigzag(count: int, teeth: int = 4, vertical: bool = False) -> Points:
    """Плавный зигзаг (треугольная волна) слева направо.

    teeth — число зубцов. vertical=True — движение сверху вниз.
    """
    if count <= 0:
        return []
    if count == 1:
        return [(-1.0, 0.0)]
    teeth = max(1, int(teeth))
    points: Points = []
    for i in range(count):
        t = i / (count - 1)
        x = -1.0 + 2.0 * t
        cycle = (t * teeth * 2.0) % 2.0
        y = 1.0 - 2.0 * abs(cycle - 1.0)  # диапазон [-1.0 .. 1.0]
        if vertical:
            points.append((y, x))
        else:
            points.append((x, y))
    return points


def gen_infinity(count: int) -> Points:
    """Лемниската / восьмёрка (Лемниската Героно), плавная замкнутая петля."""
    if count <= 0:
        return []
    points: Points = []
    for i in range(count):
        angle = 2.0 * math.pi * i / count
        x = math.cos(angle)
        y = math.sin(angle) * math.cos(angle)
        points.append((x, y))
    return points


def gen_cross(count: int) -> Points:
    """X-образный крест: две диагонали подряд."""
    if count <= 0:
        return []
    n1 = count // 2
    n2 = count - n1
    points: Points = []
    # Диагональ 1: левый-низ -> правый-верх
    for i in range(n1):
        t = i / max(n1 - 1, 1)
        points.append((-1.0 + 2.0 * t, -1.0 + 2.0 * t))
    # Диагональ 2: правый-низ -> левый-верх
    for i in range(n2):
        t = i / max(n2 - 1, 1)
        points.append((1.0 - 2.0 * t, -1.0 + 2.0 * t))
    return points


def gen_spiral(count: int, turns: float = 3.0) -> Points:
    """Спираль от края к центру."""
    if count <= 0:
        return []
    points: Points = []
    for i in range(count):
        t = i / max(count - 1, 1)
        angle = 2.0 * math.pi * turns * t
        radius = 1.0 - t
        points.append((radius * math.cos(angle), radius * math.sin(angle)))
    return points


# ---------------------------------------------------------------------------
# Реестр фигур
# ---------------------------------------------------------------------------

PATTERN_REGISTRY: Dict[str, Generator] = {
    'circle': gen_circle,
    'triangle': gen_triangle,
    'square': gen_square,
    'diamond': gen_diamond,
    'zigzag': gen_zigzag,
    'infinity': gen_infinity,
    'cross': gen_cross,
    'spiral': gen_spiral,
}

ENERGY_PATTERNS: Dict[str, List[str]] = {
    'low': ['circle', 'infinity'],
    'medium': ['triangle', 'square', 'cross'],
    'high': ['zigzag', 'diamond', 'spiral'],
}


def list_patterns() -> List[str]:
    """Возвращает список имён всех доступных фигур."""
    return sorted(PATTERN_REGISTRY.keys())


def pick_pattern(energy_level: str = 'medium') -> str:
    """Выбирает имя фигуры по динамике трека.

    'low' — круг / восьмёрка, 'medium' — треугольник / квадрат / крест,
    'high' — зигзаг / ромб / спираль.
    """
    names = ENERGY_PATTERNS.get(energy_level, ENERGY_PATTERNS['medium'])
    return random.choice(names)


# ---------------------------------------------------------------------------
# Сборка экранных координат
# ---------------------------------------------------------------------------

def build_pattern_points(
    pattern_name: str,
    count: int,
    screen_w: float,
    screen_h: float,
    is_android: bool = False,
    mirror: bool = True,
    **kwargs: Any,
) -> Points:
    """Собирает экранные координаты трассы спавна нот.

    Args:
        pattern_name: имя фигуры из PATTERN_REGISTRY.
        count: число нот (точек).
        screen_w, screen_h: размеры экрана в пикселях.
        is_android: режим Android (две эргономичные зоны больших пальцев).
        mirror: для Android — зеркальная симметрия (пары L/R подряд);
                False — поочерёдное заполнение L -> R -> L -> R.
        **kwargs: дополнительные параметры генератора фигуры
                (direction для circle, teeth/vertical для zigzag и т.д.).

    Returns:
        Список точек [(x, y), ...]. Для Android с mirror=True длина 2*count
        (пары левой/правой координат подряд).
    """
    if count <= 0:
        return []

    generator = PATTERN_REGISTRY.get(pattern_name)
    if generator is None:
        available = ', '.join(sorted(PATTERN_REGISTRY.keys()))
        raise ValueError(
            f"Неизвестный паттерн '{pattern_name}'. Доступно: {available}"
        )

    normalized = generator(count, **kwargs)

    scale = min(screen_w * 0.28, screen_h * 0.32)

    if is_android:
        cx_left = screen_w * 0.22
        cx_right = screen_w - cx_left
        cy = screen_h * 0.48

        points: Points = []
        for i, (nx, ny) in enumerate(normalized):
            lx = cx_left + nx * scale
            ly = cy + ny * scale
            if mirror:
                rx = screen_w - lx
                ry = ly
                points.append((lx, ly))
                points.append((rx, ry))
            else:
                cx = cx_left if i % 2 == 0 else cx_right
                points.append((cx + nx * scale, ly))
        return points

    # ПК-режим: одна центральная фигура под курсором мыши
    cx = screen_w * 0.5
    cy = screen_h * 0.52
    return [(cx + nx * scale, cy + ny * scale) for (nx, ny) in normalized]


# ---------------------------------------------------------------------------
# Базовые ритм-паттерны (стиль Guitar Hero)
# ---------------------------------------------------------------------------

# Каждый шаг паттерна — это список координат, которые спавнятся одновременно:
# для обычного тапа — одна точка, для аккорда — две (L + R).
TapSteps = List[List[Point]]
TapGenerator = Callable[..., TapSteps]


def _tap_cx(side: str, screen_w: float, is_android: bool) -> float:
    """X-координата стороны: эргономичные зоны Android или центр на ПК."""
    if is_android:
        return screen_w * 0.22 if side == 'L' else screen_w * 0.78
    return screen_w * 0.5  # центральная/широкая зона на ПК


def _tap_y(rng: random.Random, screen_h: float,
           lo: float = 0.35, hi: float = 0.65) -> float:
    """Y-координата в центральной зоне экрана."""
    return screen_h * rng.uniform(lo, hi)


def gen_alternate(count: int, screen_w: float, screen_h: float,
                  is_android: bool = False,
                  rng: Optional[random.Random] = None,
                  **kwargs: Any) -> TapSteps:
    """Поочерёдные тапы L -> R -> L -> R, разброс y in [0.35h .. 0.65h]."""
    rng = rng or random
    steps: TapSteps = []
    for i in range(count):
        side = 'L' if i % 2 == 0 else 'R'
        steps.append([(_tap_cx(side, screen_w, is_android),
                       _tap_y(rng, screen_h))])
    return steps


def gen_double_tap(count: int, screen_w: float, screen_h: float,
                   is_android: bool = False,
                   rng: Optional[random.Random] = None,
                   **kwargs: Any) -> TapSteps:
    """Дабл-тапы L -> L -> R -> R."""
    steps: TapSteps = []
    for i in range(count):
        side = 'L' if i % 4 in (0, 1) else 'R'
        steps.append([(_tap_cx(side, screen_w, is_android), screen_h * 0.5)])
    return steps


def gen_triple_tap(count: int, screen_w: float, screen_h: float,
                   is_android: bool = False,
                   rng: Optional[random.Random] = None,
                   **kwargs: Any) -> TapSteps:
    """Трипл-тапы L -> L -> L -> R -> R -> R."""
    steps: TapSteps = []
    for i in range(count):
        side = 'L' if i % 6 < 3 else 'R'
        steps.append([(_tap_cx(side, screen_w, is_android), screen_h * 0.5)])
    return steps


def gen_gallop(count: int, screen_w: float, screen_h: float,
               is_android: bool = False,
               rng: Optional[random.Random] = None,
               **kwargs: Any) -> TapSteps:
    """Быстрые пары L -> R со смещением по вертикали."""
    steps: TapSteps = []
    for i in range(count):
        pair = i // 2
        pos = i % 2  # 0 — левая нота пары, 1 — правая нота пары
        side = 'L' if pos == 0 else 'R'
        up = (pair % 2 == 0)
        if pos == 0:
            cy = screen_h * (0.35 if up else 0.65)
        else:
            cy = screen_h * (0.65 if up else 0.35)
        steps.append([(_tap_cx(side, screen_w, is_android), cy)])
    return steps


def gen_staircase(count: int, screen_w: float, screen_h: float,
                  is_android: bool = False,
                  rng: Optional[random.Random] = None,
                  **kwargs: Any) -> TapSteps:
    """Лестница: 3 нот по одной стороне (y плавно вверх/вниз), затем 3 по другой."""
    steps: TapSteps = []
    for i in range(count):
        group = i // 3
        pos = i % 3
        side = 'L' if group % 2 == 0 else 'R'
        t = pos / 2.0
        going_down = (group % 2 == 0)
        cy = screen_h * (0.65 - 0.30 * t) if going_down \
            else screen_h * (0.35 + 0.30 * t)
        steps.append([(_tap_cx(side, screen_w, is_android), cy)])
    return steps


def gen_anchor(count: int, screen_w: float, screen_h: float,
               is_android: bool = False,
               rng: Optional[random.Random] = None,
               anchor_side: str = 'L', **kwargs: Any) -> TapSteps:
    """Одна сторона бьёт в одну точку (якорь), вторая чередует верх/низ."""
    rng = rng or random
    steps: TapSteps = []
    other = 'R' if anchor_side == 'L' else 'L'
    for i in range(count):
        if i % 2 == 0:
            side = anchor_side
            cy = screen_h * 0.5
        else:
            side = other
            cy = screen_h * (0.35 if (i // 2) % 2 == 0 else 0.65)
        steps.append([(_tap_cx(side, screen_w, is_android), cy)])
    return steps


def gen_chord_tail(count: int, screen_w: float, screen_h: float,
                   is_android: bool = False,
                   rng: Optional[random.Random] = None,
                   **kwargs: Any) -> TapSteps:
    """Шаг 0 — аккорд (L + R; на ПК — одна центральная нота), затем хвост L / R."""
    steps: TapSteps = []
    cx_center = screen_w * 0.5
    cy_mid = screen_h * 0.5
    if is_android:
        steps.append([(_tap_cx('L', screen_w, True), cy_mid),
                      (_tap_cx('R', screen_w, True), cy_mid)])
    else:
        steps.append([(cx_center, cy_mid)])
    for i in range(1, count):
        side = 'L' if i % 2 == 1 else 'R'
        steps.append([(_tap_cx(side, screen_w, is_android), cy_mid)])
    return steps


TAP_PATTERNS: Dict[str, TapGenerator] = {
    'alternate': gen_alternate,
    'double_tap': gen_double_tap,
    'triple_tap': gen_triple_tap,
    'gallop': gen_gallop,
    'staircase': gen_staircase,
    'anchor': gen_anchor,
    'chord_tail': gen_chord_tail,
}


def list_tap_patterns() -> List[str]:
    """Возвращает список имён базовых ритм-паттернов."""
    return sorted(TAP_PATTERNS.keys())


# ---------------------------------------------------------------------------
# Диспетчер чередования ритм-паттернов и геометрических фигур
# ---------------------------------------------------------------------------

class PatternDirector:
    """Выдаёт координаты шагов для текущей ноты, чередуя базовые ритм-паттерны
    (80–85% трека) и геометрические фигуры (раз в 5–10 секунд).

    Каждый вызов next_step соответствует одной ноте во времени t и возвращает
    список экранных координат, которые должны спавниться на этой ноте.
    """

    DENSE_GAP = 0.42            # сек: максимальный интервал между «плотными» нотами
    DENSE_MIN = 5               # мин. число плотных нот для запуска фигуры
    DENSE_MAX = 12              # макс. число плотных нот для запуска фигуры
    GEOM_INTERVAL_MIN = 5.0     # сек: минимальная пауза между фигурами
    GEOM_INTERVAL_MAX = 10.0    # сек: максимальная пауза между фигурами
    FIGURE_COUNT_MIN = 8        # мин. число шагов геометрической серии
    FIGURE_COUNT_MAX = 14       # макс. число шагов геометрической серии
    RHYTHM_COUNT_MIN = 8        # мин. число шагов ритмической серии
    RHYTHM_COUNT_MAX = 14       # макс. число шагов ритмической серии

    def __init__(self, seed: Optional[int] = None) -> None:
        self.rng = random.Random(seed)
        names = list(PATTERN_REGISTRY.keys())
        # Случайный уникальный пул из 3–4 фигур на весь трек
        self.pool: List[str] = self.rng.sample(
            names, k=self.rng.randint(3, 4))
        self._series: TapSteps = []          # оставшиеся шаги текущей серии
        self._last_geometry_t: float = -math.inf
        self._geometry_cooldown_until: float = -math.inf

    @staticmethod
    def _count_density(t: float, upcoming_times: List[float]) -> int:
        """Сколько нот идёт подряд от t с интервалом <= DENSE_GAP."""
        times = sorted(upcoming_times)
        start = 0
        while start < len(times) and times[start] < t - 1e-9:
            start += 1
        if start >= len(times):
            return 0
        count = 1
        for i in range(start + 1, len(times)):
            if times[i] - times[i - 1] <= PatternDirector.DENSE_GAP:
                count += 1
            else:
                break
        return count

    def _pick_series(self, t: float, upcoming_times: List[float],
                     screen_w: float, screen_h: float,
                     is_android: bool) -> None:
        """Выбирает новую серию: геометрическую фигуру или ритм-паттерн."""
        dense = self._count_density(t, upcoming_times)
        use_geometry = (
            self.DENSE_MIN <= dense <= self.DENSE_MAX
            and t >= self._geometry_cooldown_until
        )
        if use_geometry:
            name = self.rng.choice(self.pool)
            count = self.rng.randint(self.FIGURE_COUNT_MIN, self.FIGURE_COUNT_MAX)
            raw = build_pattern_points(
                name, count, screen_w, screen_h,
                is_android=is_android, mirror=True,
            )
            if is_android:
                # Парные зеркальные точки: каждая нота — пара (L, R)
                self._series = [list(raw[i:i + 2])
                                for i in range(0, len(raw), 2)]
            else:
                # ПК: одна точка по центру фигуры на ноту
                self._series = [[p] for p in raw]
            self._last_geometry_t = t
            self._geometry_cooldown_until = t + self.rng.uniform(
                self.GEOM_INTERVAL_MIN, self.GEOM_INTERVAL_MAX)
        else:
            name = self.rng.choice(list(TAP_PATTERNS.keys()))
            count = self.rng.randint(self.RHYTHM_COUNT_MIN, self.RHYTHM_COUNT_MAX)
            generator = TAP_PATTERNS[name]
            self._series = generator(
                count, screen_w, screen_h,
                is_android=is_android, rng=self.rng,
            )

    def next_step(self, t: float, upcoming_times: List[float],
                  screen_w: float, screen_h: float,
                  is_android: bool = False) -> List[Point]:
        """Координаты следующего шага серии для ноты во времени t.

        Если серия активна — выдаёт следующий её шаг; если серия закончена —
        подбирает новую по правилам плотности нот и паузы между фигурами.
        """
        if not self._series:
            self._pick_series(t, upcoming_times, screen_w, screen_h, is_android)
        step = self._series.pop(0)
        return list(step)




# ---------------------------------------------------------------------------
# FlowDirector — генератор потоковых трасс спавна сфер FlySphere
# ---------------------------------------------------------------------------


def _smoothstep(t: float) -> float:
    """Smoothstep 0..1 — плавная интерполяция фаз и дрейфа без рывков."""
    t = max(0.0, min(1.0, float(t)))
    return t * t * (3.0 - 2.0 * t)


def _hermite(p0: Point, m0: Point, p1: Point, m1: Point, s: float) -> Point:
    """Кубический Эрмит: проходит строго через p0 (s=0) и p1 (s=1)."""
    s2 = s * s
    s3 = s2 * s
    h00 = 2.0 * s3 - 3.0 * s2 + 1.0
    h10 = s3 - 2.0 * s2 + s
    h01 = -2.0 * s3 + 3.0 * s2
    h11 = s3 - s2
    return (
        h00 * p0[0] + h10 * m0[0] + h01 * p1[0] + h11 * m1[0],
        h00 * p0[1] + h10 * m0[1] + h01 * p1[1] + h11 * m1[1],
    )


def _hermite_rail(p0: Point, p1: Point, p2: Point,
                  umid: float) -> Callable[[float], Point]:
    """Плавная рельса через узлы p0 (u=0), p1 (u=umid), p2 (u=1).

    Оба сегмента — кубический Эрмит с общей касательной в p1, поэтому
    рельса не имеет углов и точно проходит через все три узла. Все
    параметры замыкаются по значению — нет багов позднего связывания.
    """
    d01 = (p1[0] - p0[0], p1[1] - p0[1])
    d12 = (p2[0] - p1[0], p2[1] - p1[1])
    mid = ((d01[0] + d12[0]) * 0.5, (d01[1] + d12[1]) * 0.5)

    def rail(u: float) -> Point:
        u = max(0.0, min(1.0, float(u)))
        if u <= umid:
            s = u / umid if umid > 0.0 else 1.0
            return _hermite(p0, d01, p1, mid, s)
        s = (u - umid) / (1.0 - umid) if umid < 1.0 else 0.0
        return _hermite(p1, mid, p2, d12, s)

    return rail


# ---------------------------------------------------------------------------
# FlowDirector — генератор трасс спавна сфер FlySphere (Android-режим)
# ---------------------------------------------------------------------------


class FlowDirector:
    """Все траектории приводят сферы в две целевые точки реза на нижней
    панели (зонах больших пальцев): левая — (lx = 0.22*w, ly = 0.22*h),
    правая — (rx = 0.78*w, ry = 0.22*h).

    spawn_specs(hit_time, screen_w, screen_h, kind='onset') -> [spec, ...]
    spec = {'path_fn': now -> (x, y), 'rise': float, 'max_life': float,
            'depth_scale': bool, 'tx': float, 'ty': float}

    В момент now == hit_time сфера находится в точке (tx, ty), затем
    продолжает движение вниз за нижний край экрана до истечения max_life.
    y растёт от верха экрана к низу: старт строго над верхним краем
    (y0 = h + 65), финиш ниже нижнего края (y < -40).
    """

    # Целевые точки реза на нижней панели (нормировано по размеру экрана).
    TARGET_LX = 0.22
    TARGET_RX = 0.78
    TARGET_Y = 0.22
    TARGET_JITTER = 0.04   # допустимое отклонение +-0.04*w по X (волны/ряды)

    START_TOP_OFFSET = 65.0   # y0 = h + 65: старт строго над верхним краем
    EXIT_Y = -60.0            # финиш ниже нижнего края (y < -40)
    RISE_FIXED = 1.15         # фиксированное время спуска до линии реза (сек)

    # Временные диапазоны трека.
    BAND1_END = 10.0   # < 10.0 : только 'columns'
    BAND2_END = 22.0   # 10.0 .. 22.0 : 'columns' + 'waves'
    SWITCH_EVERY = (5.0, 8.0)  # сек: бесшовная смена типа траектории после 22.0

    # Длины серий (в шагах/нотах).
    BAND1_COUNT = (4, 6)
    BAND2_COUNT = (6, 8)
    BAND3_COUNT = (8, 12)

    # Длительность полёта (секунды).
    RISE_MIN, RISE_MAX = 0.45, 0.75
    LIFE_MIN, LIFE_MAX = 1.70, 2.20   # чтобы сфера гарантированно вышла за y < -40
    LOOP_RISE_MIN, LOOP_RISE_MAX = 0.70, 1.00
    LOOP_LIFE_MIN, LOOP_LIFE_MAX = 1.80, 2.40

    # Горизонтальные встречные паттерны.
    HORIZ_RISE = 1.15          # фиксированное время полёта (сек)
    HORIZ_START_OFFSET = 65.0  # старт за краем экрана (x = -65 или w + 65)
    HORIZ_LEFT_X = 0.16        # левая линия реза
    HORIZ_RIGHT_X = 0.84       # правая линия реза
    HORIZ_Y_TOP = 0.64         # верхняя полоса
    HORIZ_Y_BOT = 0.32         # нижняя полоса
    HORIZ_SQ_TOP = 0.56        # сжатый верхний y
    HORIZ_SQ_BOT = 0.40        # сжатый нижний y
    HORIZ_KINDS = ('horiz_rows', 'reverse_horiz_rows',
                   'horiz_alternating', 'reverse_horiz_alternating',
                   'horiz_squeeze', 'reverse_horiz_squeeze')

    PATH_KINDS = ('columns', 'waves', 'cross', 'center_loops',
                  'zigzag', 'cascade', 'squeeze', 'tunnel')

    # Режимы, подбираемые по плотности нот (интервалу gap между нотами).
    MEDIUM_MODES = ('zigzag', 'cascade', 'waves', 'columns')
    DROP_MODES = ('squeeze', 'cross', 'center_loops', 'tunnel', 'zigzag')

    # Все режимы, допустимые в timeline (проверяются в _timeline_mode /
    # _build_series). 'columns' — алиас 'col_single'.
    TIMELINE_MODES = (
        'columns', 'col_single', 'col_double', 'col_triple', 'col_pairs',
        'waves', 'cross', 'center_loops',
        'zigzag', 'cascade', 'squeeze', 'tunnel',
        'horiz_rows', 'reverse_horiz_rows',
        'horiz_alternating', 'reverse_horiz_alternating',
        'horiz_squeeze', 'reverse_horiz_squeeze',
    )

    def __init__(self, seed: Optional[int] = None,
                 timeline: Optional[List[Tuple[float, str]]] = None) -> None:
        self.rng = random.Random(seed)
        self._plan: List[List[Tuple[str, float, float, str]]] = []
        # очередь шагов; каждый шаг — список кортежей (side, tx, ty, kind)
        self._next_switch_at: Optional[float] = None
        self._current_kind: str = 'columns'
        self._series_index: int = 0
        self._prev_hit_time: Optional[float] = None
        self.timeline = timeline  # список [(start_sec, mode_name), ...]

    # ---------------------------------------------------------- вспомогательные

    @staticmethod
    def _u(now: float, hit_time: float, rise: float,
           max_life: float) -> float:
        """Нормированный момент жизни сферы: 0 — старт,
        rise / max_life — попадание в цель при now == hit_time."""
        return min(max((now - hit_time + rise) / max_life, 0.0), 1.0)

    @staticmethod
    def _target_xy(side: str, w: float, h: float) -> Tuple[float, float]:
        tx = w * 0.22 if side == 'L' else w * 0.78
        return tx, h * 0.22

    def _jitter_tx(self, tx: float, w: float, allow: bool) -> float:
        """Небольшое смещение цели +-0.04*w по X (только для волн/рядов)."""
        if not allow:
            return tx
        return tx + self.rng.uniform(
            -self.TARGET_JITTER, self.TARGET_JITTER) * w

    def _waves_tx(self, idx: int, side: str, w: float) -> float:
        """Треугольная пила для режима 'waves': k по фазе idx % 4
        (-1.0, 0, 1.0, 0), tx = w*(0.26 + 0.11*k) для L,
        симметрично tx = w - lx для R."""
        k = (-1.0, 0.0, 1.0, 0.0)[idx % 4]
        lx = w * (0.26 + 0.11 * k)
        return lx if side == 'L' else w - lx

    def _flight(self, kind: str) -> Tuple[float, float]:
        """Время взлёта rise и общее время жизни max_life полёта."""
        if kind == 'center_loops':
            rise = self.rng.uniform(self.LOOP_RISE_MIN, self.LOOP_RISE_MAX)
            life = self.rng.uniform(self.LOOP_LIFE_MIN, self.LOOP_LIFE_MAX)
        else:
            rise = self.RISE_FIXED           # константное время спуска (Guitar Hero)
            life = self.rng.uniform(self.LIFE_MIN, self.LIFE_MAX)
        if life < rise + 0.30:
            life = rise + 0.30
        return rise, life

    def _timeline_mode(self, hit_time: float) -> Optional[str]:
        """Вернуть режим из активного интервала timeline для hit_time,
        или None, если hit_time попадает до первого интервала
        либо имя режима отсутствует в TIMELINE_MODES."""
        if not self.timeline:
            return None
        mode: Optional[str] = None
        for start_sec, name in self.timeline:
            if hit_time >= start_sec:
                mode = name if name in self.TIMELINE_MODES else None
            else:
                break
        return mode

    # ----------------------------------------------------------- траектории

    def _build_path_fn(
        self,
        kind: str,
        w: float,
        h: float,
        side: str,
        tx: float,
        ty: float,
        rise: float,
        max_life: float,
        hit_time: float,
    ) -> Callable[[float], Point]:
        """path_fn(now): плавно ведёт сферу от старта через (tx, ty) в
        now == hit_time и далее вниз за нижний край экрана (y < -40)."""
        y0 = h + self.START_TOP_OFFSET       # старт над верхним краем (y0 = h + 65)
        drop = y0 - ty                       # вертикальное смещение до линии реза

        if kind == 'columns':
            # Вертикальная колонка (Guitar Hero): x = tx постоянно,
            # y — строгая линейная функция u (константная vy, без рывков).
            def path_fn(now: float,
                        _y0: float = y0, _drop: float = drop,
                        _tx: float = tx, _rise: float = rise,
                        _hit: float = hit_time) -> Point:
                u = (now - (_hit - _rise)) / _rise
                return (_tx, _y0 - _drop * u)

            return path_fn

        if kind == 'waves':
            # Строгий вертикальный спуск: x = tx постоянно на всём протяжении полёта.
            def path_fn(now: float,
                        _y0: float = y0, _drop: float = drop,
                        _tx: float = tx, _rise: float = rise, _hit: float = hit_time) -> Point:
                u = (now - (_hit - _rise)) / _rise
                return (_tx, _y0 - _drop * u)

            return path_fn

        if kind == 'cross':
            # Перекрёстная подача из противоположного верхнего угла.
            x0 = w * 0.88 if side == 'L' else w * 0.12
            def path_fn(now: float,
                        _y0: float = y0, _drop: float = drop,
                        _x0: float = x0, _tx: float = tx,
                        _rise: float = rise, _hit: float = hit_time) -> Point:
                u = (now - (_hit - _rise)) / _rise
                x = _x0 + (_tx - _x0) * u
                return (x, _y0 - _drop * u)

            return path_fn

        if kind in ('zigzag', 'cascade', 'squeeze'):
            # Строгий вертикальный спуск: x = tx неизменно,
            # y — линейная функция u (константная vy, rise = 1.15).
            def path_fn(now: float,
                        _y0: float = y0, _drop: float = drop,
                        _tx: float = tx, _rise: float = rise,
                        _hit: float = hit_time) -> Point:
                u = (now - (_hit - _rise)) / _rise
                return (_tx, _y0 - _drop * u)

            return path_fn

        if kind == 'tunnel':
            # Дуговой выброс из центра в сторону цели реза (depth_scale).
            p0 = (w * 0.5, h * 0.65)
            p2 = (tx, h * 0.22)
            _sign = 1.0 if side == 'R' else -1.0
            m_out = (_sign * 0.4 * w, -0.8 * h)
            m_in = (_sign * 0.1 * w, 0.35 * h)

            def path_fn(now: float,
                        _p0: Point = p0, _p2: Point = p2,
                        _m_out: Point = m_out, _m_in: Point = m_in,
                        _hit: float = hit_time,
                        _rise: float = rise,
                        _life: float = max_life) -> Point:
                u = self._u(now, _hit, _rise, _life)
                return _hermite(_p0, _m_out, _p2, _m_in, u)

            return path_fn

        # center_loops: выход из глубины центра петлёй в точку реза.
        p0 = (w * 0.5, h * 0.52)
        _side_sign = 1.0 if side == 'R' else -1.0
        p1 = (w * 0.5 + _side_sign * w * 0.24, h * 0.68)
        p2 = (tx, ty)
        umid = 0.5
        m_up = (0.0, 0.45 * h)       # стартовый касание: из центра вверх
        m_down = (0.0, -0.55 * h)    # в цели и при выходе: движение вниз

        def path_fn(now: float,
                    _p0: Point = p0, _p1: Point = p1, _p2: Point = p2,
                    _umid: float = umid, _m_up: Point = m_up,
                    _m_down: Point = m_down, _hit: float = hit_time,
                    _rise: float = rise, _life: float = max_life) -> Point:
            u = self._u(now, _hit, _rise, _life)
            if u <= _umid:
                s = u / _umid if _umid > 0.0 else 1.0
                return _hermite(_p0, _m_up, _p1, _m_down, s)
            s = (u - _umid) / (1.0 - _umid) if _umid < 1.0 else 0.0
            return _hermite(_p1, _m_down, _p2, _m_down, s)

        if kind in self.HORIZ_KINDS:
            # Горизонтальный встречный полёт: konstanta vx, фиксированный rise,
            # y задаётся целевым ty (верхняя/нижняя полоса).
            rise = self.HORIZ_RISE
            x0 = -self.HORIZ_START_OFFSET if side == 'L' \
                else w + self.HORIZ_START_OFFSET
            vx = (tx - x0) / rise
            is_squeeze = kind in ('horiz_squeeze', 'reverse_horiz_squeeze')
            y_base = ty
            y_sq = y_base
            if is_squeeze:
                y_sq = (h * self.HORIZ_SQ_TOP
                        if abs(ty - h * self.HORIZ_Y_TOP) < 1e-9
                        else h * self.HORIZ_SQ_BOT)

            def path_fn(now: float,
                        _x0: float = x0, _vx: float = vx,
                        _hit: float = hit_time, _rise: float = rise,
                        _y_base: float = y_base,
                        _is_squeeze: bool = is_squeeze,
                        _y_sq: float = y_sq) -> Point:
                elapsed = now - (_hit - _rise)
                x = _x0 + _vx * elapsed
                if _is_squeeze:
                    u = elapsed / _rise
                    squeeze = math.sin(math.pi * u)
                    y = _y_base + (_y_sq - _y_base) * squeeze
                else:
                    y = _y_base
                return (x, y)

            return path_fn

        return path_fn

    # -------------------------------------------------------- спецификация нота

    def _make_spec(self, hit_time: float, w: float, h: float, side: str,
                   tx: float, ty: float, kind: str, rise: float,
                   life: float) -> Dict[str, Any]:
        path_fn = self._build_path_fn(kind, w, h, side, tx, ty, rise, life, hit_time)
        return {
            'path_fn': path_fn,
            'rise': float(rise),
            'max_life': float(life),
            'depth_scale': bool(kind in ('center_loops', 'tunnel')),
            'tx': float(tx),
            'ty': float(ty),
        }

    # ----------------------------------------------------------- выбор серии

    def _band(self, hit_time: float) -> int:
        if hit_time < self.BAND1_END:
            return 1
        if hit_time < self.BAND2_END:
            return 2
        return 3

    def _series_band1(self, hit_time: float, w: float, h: float):
        # Только 'columns': прямые колонки, поочерёдные вылеты L -> R -> L -> R.
        count = self.rng.randint(*self.BAND1_COUNT)
        plan: List[List[Tuple[str, float, float, str]]] = []
        for i in range(count):
            side = 'L' if i % 2 == 0 else 'R'
            tx, ty = self._target_xy(side, w, h)
            plan.append([(side, tx, ty, 'columns')])
        return plan

    def _series_band2(self, hit_time: float, w: float, h: float):
        # Чередование 'columns' и 'waves', двойные тапы L-L -> R-R.
        count = self.rng.randint(*self.BAND2_COUNT)
        kind = 'columns' if self._series_index % 2 == 0 else 'waves'
        self._series_index += 1
        plan: List[List[Tuple[str, float, float, str]]] = []
        for i in range(count):
            side = 'L' if (i // 2) % 2 == 0 else 'R'
            tx, ty = self._target_xy(side, w, h)
            if kind == 'waves':
                tx = self._waves_tx(i, side, w)
            else:
                tx = self._jitter_tx(tx, w, False)
            plan.append([(side, tx, ty, kind)])
        return plan

    def _series_band3(self, hit_time: float, w: float, h: float,
                      kind: str):
        # Основная фаза: все четыре типа, короткие ряды 8-12 сфер.
        count = self.rng.randint(*self.BAND3_COUNT)
        plan: List[List[Tuple[str, float, float, str]]] = []
        for i in range(count):
            side = 'L' if i % 2 == 0 else 'R'
            tx, ty = self._target_xy(side, w, h)
            if kind == 'waves':
                tx = self._waves_tx(i, side, w)
            else:
                tx = self._jitter_tx(
                    tx, w, kind in ('cross', 'center_loops'))
            plan.append([(side, tx, ty, kind)])
        return plan
    # ----------------------------------------------------------- подбор цели по режиму

    def _zigzag_tx(self, idx: int, side: str, w: float) -> float:
        """Треугольная пила с шагом 4 нот: k = [-1.0, 0.0, +1.0, 0.0],
        tx = w * (0.27 + 0.12 * k) для L, зеркально tx = w - lx для R."""
        k = (-1.0, 0.0, 1.0, 0.0)[idx % 4]
        lx = w * (0.27 + 0.12 * k)
        return lx if side == 'L' else w - lx

    def _kind_tx(self, kind: str, side: str, w: float, idx: int) -> float:
        """Целевая tx для заданного режима (используется для пар L + R)."""
        if kind == 'waves':
            return self._waves_tx(idx, side, w)
        if kind == 'zigzag':
            return self._zigzag_tx(idx, side, w)
        return w * 0.22 if side == 'L' else w * 0.78

    # ----------------------------------------------------------- строители серий

    def _series_col_single(self, hit_time: float, w: float, h: float):
        """Одиночные колонки: строго 1 сфера за шаг, чередование L -> R -> L -> R."""
        count = self.rng.randint(*self.BAND1_COUNT)
        plan: List[List[Tuple[str, float, float, str]]] = []
        for i in range(count):
            side = 'L' if i % 2 == 0 else 'R'
            tx, ty = self._target_xy(side, w, h)
            plan.append([(side, tx, ty, 'columns')])
        return plan

    def _series_col_double(self, hit_time: float, w: float, h: float):
        """Двойные колонки: строго 1 сфера за шаг сериями L -> L -> R -> R."""
        count = self.rng.randint(*self.BAND1_COUNT)
        plan: List[List[Tuple[str, float, float, str]]] = []
        for i in range(count):
            phase = i % 4
            side = 'L' if phase < 2 else 'R'
            tx, ty = self._target_xy(side, w, h)
            plan.append([(side, tx, ty, 'columns')])
        return plan

    def _series_col_triple(self, hit_time: float, w: float, h: float):
        """Тройные колонки: строго 1 сфера за шаг сериями L -> L -> L -> R -> R -> R."""
        count = self.rng.randint(*self.BAND1_COUNT)
        plan: List[List[Tuple[str, float, float, str]]] = []
        for i in range(count):
            phase = i % 6
            side = 'L' if phase < 3 else 'R'
            tx, ty = self._target_xy(side, w, h)
            plan.append([(side, tx, ty, 'columns')])
        return plan

    def _series_col_pairs(self, hit_time: float, w: float, h: float):
        """Синхронные пары колонок: на каждый шаг обе сферы L + R одновременно."""
        count = self.rng.randint(*self.BAND1_COUNT)
        plan: List[List[Tuple[str, float, float, str]]] = []
        tx_l, ty = self._target_xy('L', w, h)
        tx_r, _ = self._target_xy('R', w, h)
        for _ in range(count):
            plan.append([('L', tx_l, ty, 'columns'), ('R', tx_r, ty, 'columns')])
        return plan

    def _series_waves(self, hit_time: float, w: float, h: float):
        count = self.rng.randint(*self.BAND2_COUNT)
        plan: List[List[Tuple[str, float, float, str]]] = []
        for i in range(count):
            side = 'L' if i % 2 == 0 else 'R'
            plan.append([(side, self._waves_tx(i, side, w), h * 0.22, 'waves')])
        return plan

    def _series_zigzag(self, hit_time: float, w: float, h: float):
        count = self.rng.randint(*self.BAND3_COUNT)
        plan: List[List[Tuple[str, float, float, str]]] = []
        for i in range(count):
            side = 'L' if i % 2 == 0 else 'R'
            plan.append([(side, self._zigzag_tx(i, side, w), h * 0.22, 'zigzag')])
        return plan

    def _series_cascade(self, hit_time: float, w: float, h: float):
        """6 нот: tx смещается от внешнего края к внутренним (длинный свайп)."""
        count = 6
        plan: List[List[Tuple[str, float, float, str]]] = []
        for i in range(count):
            side = 'L' if i % 2 == 0 else 'R'
            f = i / (count - 1)
            if side == 'L':
                tx = w * (0.14 + 0.26 * f)      # 0.14w -> 0.40w
            else:
                tx = w * (0.86 - 0.26 * f)      # 0.86w -> 0.60w
            plan.append([(side, tx, h * 0.22, 'cascade')])
        return plan

    def _series_squeeze(self, hit_time: float, w: float, h: float):
        """Пары L + R: сужение с краёв (0.14w/0.86w) к центру (0.38w/0.62w) и назад."""
        count = self.rng.randint(6, 10)
        plan: List[List[Tuple[str, float, float, str]]] = []
        for i in range(count):
            f = i / max(1, count - 1)
            t = 2.0 * f if f <= 0.5 else 2.0 * (1.0 - f)   # 0 -> 1 -> 0
            tx_l = w * (0.14 + 0.24 * t)                    # 0.14w -> 0.38w -> 0.14w
            tx_r = w * (0.86 - 0.24 * t)                    # 0.86w -> 0.62w -> 0.86w
            plan.append([('L', tx_l, h * 0.22, 'squeeze'),
                         ('R', tx_r, h * 0.22, 'squeeze')])
        return plan

    def _series_tunnel(self, hit_time: float, w: float, h: float):
        count = self.rng.randint(6, 10)
        plan: List[List[Tuple[str, float, float, str]]] = []
        for i in range(count):
            side = 'L' if i % 2 == 0 else 'R'
            tx = w * 0.22 if side == 'L' else w * 0.78
            plan.append([(side, tx, h * 0.22, 'tunnel')])
        return plan

    def _series_cross(self, hit_time: float, w: float, h: float):
        count = self.rng.randint(*self.BAND3_COUNT)
        plan: List[List[Tuple[str, float, float, str]]] = []
        for i in range(count):
            side = 'L' if i % 2 == 0 else 'R'
            tx, ty = self._target_xy(side, w, h)
            tx = self._jitter_tx(tx, w, True)
            plan.append([(side, tx, ty, 'cross')])
        return plan

    def _series_center_loops(self, hit_time: float, w: float, h: float):
        count = self.rng.randint(*self.BAND3_COUNT)
        plan: List[List[Tuple[str, float, float, str]]] = []
        for i in range(count):
            side = 'L' if i % 2 == 0 else 'R'
            tx, ty = self._target_xy(side, w, h)
            tx = self._jitter_tx(tx, w, True)
            plan.append([(side, tx, ty, 'center_loops')])
        return plan

    def _series_horiz_rows(self, hit_time: float, w: float, h: float):
        """Прямые встречные строки: верх -> (L->R), низ <- (R->L)."""
        count = self.rng.randint(6, 10)
        plan: List[List[Tuple[str, float, float, str]]] = []
        y_top = h * self.HORIZ_Y_TOP
        y_bot = h * self.HORIZ_Y_BOT
        tx_r = w * self.HORIZ_RIGHT_X
        tx_l = w * self.HORIZ_LEFT_X
        for _ in range(count):
            plan.append([('L', tx_r, y_top, 'horiz_rows'),
                         ('R', tx_l, y_bot, 'horiz_rows')])
        return plan

    def _series_reverse_horiz_rows(self, hit_time: float, w: float, h: float):
        """Обратные встречные строки: верх <- (R->L), низ -> (L->R)."""
        count = self.rng.randint(6, 10)
        plan: List[List[Tuple[str, float, float, str]]] = []
        y_top = h * self.HORIZ_Y_TOP
        y_bot = h * self.HORIZ_Y_BOT
        tx_r = w * self.HORIZ_RIGHT_X
        tx_l = w * self.HORIZ_LEFT_X
        for _ in range(count):
            plan.append([('R', tx_l, y_top, 'reverse_horiz_rows'),
                         ('L', tx_r, y_bot, 'reverse_horiz_rows')])
        return plan

    def _series_horiz_alternating(self, hit_time: float, w: float, h: float):
        """Поочерёдные/двойные тапы и пары верх+низ, направление как horiz_rows."""
        count = self.rng.randint(6, 10)
        plan: List[List[Tuple[str, float, float, str]]] = []
        y_top = h * self.HORIZ_Y_TOP
        y_bot = h * self.HORIZ_Y_BOT
        tx_r = w * self.HORIZ_RIGHT_X
        tx_l = w * self.HORIZ_LEFT_X
        for i in range(count):
            phase = i % 3
            if phase == 0:
                plan.append([('L', tx_r, y_top, 'horiz_alternating')])
            elif phase == 1:
                plan.append([('R', tx_l, y_bot, 'horiz_alternating')])
            else:
                plan.append([('L', tx_r, y_top, 'horiz_alternating'),
                             ('R', tx_l, y_bot, 'horiz_alternating')])
        return plan

    def _series_reverse_horiz_alternating(self, hit_time: float, w: float, h: float):
        """Те же поочерёдные тапы с обратным направлением."""
        count = self.rng.randint(6, 10)
        plan: List[List[Tuple[str, float, float, str]]] = []
        y_top = h * self.HORIZ_Y_TOP
        y_bot = h * self.HORIZ_Y_BOT
        tx_r = w * self.HORIZ_RIGHT_X
        tx_l = w * self.HORIZ_LEFT_X
        for i in range(count):
            phase = i % 3
            if phase == 0:
                plan.append([('R', tx_l, y_top, 'reverse_horiz_alternating')])
            elif phase == 1:
                plan.append([('L', tx_r, y_bot, 'reverse_horiz_alternating')])
            else:
                plan.append([('R', tx_l, y_top, 'reverse_horiz_alternating'),
                             ('L', tx_r, y_bot, 'reverse_horiz_alternating')])
        return plan

    def _series_horiz_squeeze(self, hit_time: float, w: float, h: float):
        """Сведение/разведение по высоте, направление как horiz_rows."""
        count = self.rng.randint(6, 10)
        plan: List[List[Tuple[str, float, float, str]]] = []
        y_top = h * self.HORIZ_Y_TOP
        y_bot = h * self.HORIZ_Y_BOT
        tx_r = w * self.HORIZ_RIGHT_X
        tx_l = w * self.HORIZ_LEFT_X
        for _ in range(count):
            plan.append([('L', tx_r, y_top, 'horiz_squeeze'),
                         ('R', tx_l, y_bot, 'horiz_squeeze')])
        return plan

    def _series_reverse_horiz_squeeze(self, hit_time: float, w: float, h: float):
        """Сведение/разведение по высоте с обратным направлением."""
        count = self.rng.randint(6, 10)
        plan: List[List[Tuple[str, float, float, str]]] = []
        y_top = h * self.HORIZ_Y_TOP
        y_bot = h * self.HORIZ_Y_BOT
        tx_r = w * self.HORIZ_RIGHT_X
        tx_l = w * self.HORIZ_LEFT_X
        for _ in range(count):
            plan.append([('R', tx_l, y_top, 'reverse_horiz_squeeze'),
                         ('L', tx_r, y_bot, 'reverse_horiz_squeeze')])
        return plan

    def _build_series(self, mode: str, hit_time: float, w: float, h: float):
        if mode == 'columns' or mode == 'col_single':
            return self._series_col_single(hit_time, w, h)
        if mode == 'col_double':
            return self._series_col_double(hit_time, w, h)
        if mode == 'col_triple':
            return self._series_col_triple(hit_time, w, h)
        if mode == 'col_pairs':
            return self._series_col_pairs(hit_time, w, h)
        if mode == 'waves':
            return self._series_waves(hit_time, w, h)
        if mode == 'zigzag':
            return self._series_zigzag(hit_time, w, h)
        if mode == 'cascade':
            return self._series_cascade(hit_time, w, h)
        if mode == 'squeeze':
            return self._series_squeeze(hit_time, w, h)
        if mode == 'tunnel':
            return self._series_tunnel(hit_time, w, h)
        if mode == 'cross':
            return self._series_cross(hit_time, w, h)
        if mode == 'center_loops':
            return self._series_center_loops(hit_time, w, h)
        if mode == 'horiz_rows':
            return self._series_horiz_rows(hit_time, w, h)
        if mode == 'reverse_horiz_rows':
            return self._series_reverse_horiz_rows(hit_time, w, h)
        if mode == 'horiz_alternating':
            return self._series_horiz_alternating(hit_time, w, h)
        if mode == 'reverse_horiz_alternating':
            return self._series_reverse_horiz_alternating(hit_time, w, h)
        if mode == 'horiz_squeeze':
            return self._series_horiz_squeeze(hit_time, w, h)
        if mode == 'reverse_horiz_squeeze':
            return self._series_reverse_horiz_squeeze(hit_time, w, h)
        return self._series_col_single(hit_time, w, h)

    # ----------------------------------------------------------- точка входа

    def spawn_specs(self, hit_time: float, screen_w: float, screen_h: float,
                    kind: str = 'onset') -> List[Dict[str, Any]]:
        # Спецификации для 1 или 2 сфер FlySphere на ноту во времени hit_time.
        #
        # kind:
        #     'onset' — следующий шаг текущей серии;
        #     'kick' / 'snare' — форсирует синхронную пару L + R в плотном режиме.
        # Выбор режима привязан к реальной плотности нот (интервалу gap).
        w = float(screen_w)
        h = float(screen_h)
        hit_time = float(hit_time)

        gap: Optional[float] = None
        if self._prev_hit_time is not None:
            gap = hit_time - self._prev_hit_time
        self._prev_hit_time = hit_time

        if self.timeline is not None:
            timeline_mode = self._timeline_mode(hit_time)
            if timeline_mode is not None:
                mode = timeline_mode
            elif hit_time < 8.0 or (gap is not None and gap > 0.55):
                mode = 'columns'
            elif gap is not None and gap <= 0.32:
                mode = self.rng.choice(self.DROP_MODES)
            else:
                mode = self.rng.choice(self.MEDIUM_MODES)
        elif hit_time < 8.0 or (gap is not None and gap > 0.55):
            # начало трека или тихая яма — спокойные колонки L -> R
            mode = 'columns'
        elif gap is not None and gap <= 0.32:
            # дроп / плотная серия
            mode = self.rng.choice(self.DROP_MODES)
        else:
            # средний темп / разгон
            mode = self.rng.choice(self.MEDIUM_MODES)

        if not self._plan:
            self._plan = self._build_series(mode, hit_time, w, h)

        step = list(self._plan.pop(0))

        # Синхронная пара L + R на сильном бите (kick / snare) в плотном режиме.
        if (mode in self.DROP_MODES and kind in ('kick', 'snare')
                and len(step) == 1):
            _, _, _, pkind = step[0]
            pair = []
            for s in ('L', 'R'):
                tx = self._kind_tx(pkind, s, w, 0)
                pair.append((s, tx, h * 0.22, pkind))
            step = pair

        specs: List[Dict[str, Any]] = []
        for (side, tx, ty, pkind) in step:
            if pkind in self.HORIZ_KINDS:
                rise = self.HORIZ_RISE
                x0 = -self.HORIZ_START_OFFSET if side == 'L' \
                    else w + self.HORIZ_START_OFFSET
                vx = abs(tx - x0) / rise
                life = (w + 2.0 * self.HORIZ_START_OFFSET) / vx + 0.15
            else:
                rise, life = self._flight(pkind)
            specs.append(self._make_spec(hit_time, w, h, side, tx, ty,
                                         pkind, rise, life))
        return specs

if __name__ == '__main__':
    # Самостоятельная проверка FlowDirector (Android-режим).
    # Инварианты: попадание в (tx, ty) ровно при now == hit_time, старт над
    # верхним краем экрана (y = h + 65), уход ниже нижнего края (y < -40)
    # к концу жизни, цели только в зонах больших пальцев (0.22w / 0.78w
    # с допуском +-0.04*w).
    director = FlowDirector(seed=20261201)
    w, h = 1280.0, 720.0
    lx, rx = w * 0.22, w * 0.78
    ty = h * 0.22
    n_notes = n_sync = n_loops = 0
    kinds = ['onset', 'onset', 'kick', 'onset', 'snare']
    t = 0.0
    k = 0
    while t < 45.0:
        kind = kinds[k % len(kinds)]
        k += 1
        specs = director.spawn_specs(t, w, h, kind=kind)
        assert specs, 'ожидались спецификации сфер'
        for s in specs:
            n_notes += 1
            if kind in ('kick', 'snare') and len(specs) == 2:
                n_sync += 1
            if s['depth_scale']:
                n_loops += 1
            # 1) сфера в цели ровно в момент now == hit_time
            xh, yh = s['path_fn'](t)
            assert math.hypot(xh - s['tx'], yh - s['ty']) < 1e-6, (t, s)
            # 2) цель — в левой или правой зоне большого пальца
            assert (abs(s['tx'] - lx) <= 0.04 * w + 1e-6
                    or abs(s['tx'] - rx) <= 0.04 * w + 1e-6), s['tx']
            assert abs(s['ty'] - ty) < 1e-6, s['ty']
            # 3) старт: над верхним краем (y0 = h + 65)
            x0, y0 = s['path_fn'](t - s['rise'])
            if s['depth_scale']:
                # center_loops: старт в центре экрана
                assert math.hypot(x0 - w * 0.5, y0 - h * 0.52) < 1e-6
            else:
                assert abs(y0 - (h + 65.0)) < 1e-6, y0
                assert 0.0 <= x0 <= w, x0
            # 4) финиш: ниже нижнего края экрана (y < -40)
            _, y1 = s['path_fn'](t - s['rise'] + s['max_life'])
            assert y1 < -40.0, y1
            # 5) до момента реза траектория по X в пределах экрана
            #    (с небольшим запасом); после hit_time лёт продолжается
            #    по тому же вектору до выхода за противоположный край.
            for i in range(11):
                now = t - s['rise'] + s['rise'] * i / 10.0
                x, _ = s['path_fn'](now)
                assert -50.0 <= x <= w + 50.0, (x, t)
        t += 0.25
    print(f'нот всего: {n_notes}, синхронных пар L+R: {n_sync}, '
          f'петель центра: {n_loops}')
    assert n_sync > 0
    print('OK — все траектории приводят сферы к целям реза на нижней панели')
