# -*- coding: utf-8 -*-
"""Механика 4-го режима спавна: «Потоковые ряды» (архитектура «лидер + прицеп»).

Белые звёзды летят квадратичными дугами через весь экран ровными рядами
в ограниченном временном окне трека. Волны чередуются:
одиночный ряд -> два пересекающихся ряда -> одиночный -> ...

Каждый ряд — лидер плюс «прицепом»: лидер едет с постоянной скоростью
STREAM_SPEED по дискретизированной дуге, остальные сферы ряда следуют за
ним по той же таблице точек с фиксированным интервалом дистанции
STREAM_SPACING_PX.
"""

import math
import random

from kivy.core.window import Window

STREAM_WINDOWS = {
    'blue-marine': [(32.0, 42.0)],
    'blue_marine': [(32.0, 42.0)],
    'chaoz_fantasy': [(48.0, 72.0)],
    'chaoz fantasy': [(48.0, 72.0)],
    'Red_13': [(40.0, 61.0), (73.0, 86.0)],
    'red_13': [(40.0, 61.0), (73.0, 86.0)],
    'red-13': [(40.0, 61.0), (73.0, 86.0)],
    'red 13': [(40.0, 61.0)],
    'sparkler': [(35.0, 53.0)],
}
STREAM_SPEED = 315.0        # постоянная скорость лидера и всего ряда (пикселей в секунду)
STREAM_SPACING_PX = 68.0     # фиксированное расстояние между соседними сферами в ряду (пиксели)
STREAM_WAVE_GAP = 1.0       # пауза между хвостом одной волны и головой следующей (секунды)
STREAM_WAVE_OVERLAP_DT = 0.35  # нахлёст волн: следующая пара начинает вылезать с краёв, пока хвост текущей пары ещё дорезается (секунды)

STREAM_STAR_RGB = (1.0, 1.0, 1.0)

_MARGIN = 55.0              # отступ за границу экрана для старта/финиша (пиксели)
_STEP_PX = 2.0              # шаг дискретизации дуги (пиксели)
_BEZIER_SEGMENTS = 80       # число сегментов для аппроксимации длины квадратичной Безье
_SIDES = ('left', 'right', 'top', 'bottom')
_OPPOSITE = {'left': 'right', 'right': 'left', 'top': 'bottom', 'bottom': 'top'}


class StreamSpawner:
    """Планирует и выдаёт сферы потоковых рядов по очереди queue."""

    def __init__(self):
        self.reset()

    def reset(self):
        """Сброс волны, очереди и таймера следующей волны."""
        self.wave_idx = 0
        self.queue = []
        self.next_wave_t = 0.0
        self._target_first_cross_t = None
        self._rings = []
        group = getattr(self, '_rings_group', None)
        if group is not None:
            group.clear()

    # ------------------------------------------------------------------ окно
    def _get_window(self, map_name, track_title, now=None):
        """Вернёт активное (start_t, end_t) для трека на момент now или None.

        STREAM_WINDOWS хранит для каждого трека либо одно окно (start, end),
        либо список окон [(start, end), ...] — оба формата поддерживаются.
        """
        candidates = []
        for nm in (track_title, map_name):
            if not nm:
                continue
            nm = str(nm).lower()
            if nm.endswith('.mp3'):
                nm = nm[:-4]
            candidates.append(nm)
            if '/' in nm or '\\' in nm:
                candidates.append(nm.replace('\\', '/').rsplit('/', 1)[-1])
        raw = None
        for name in candidates:
            if name in STREAM_WINDOWS:
                raw = STREAM_WINDOWS[name]
                break
        if raw is None:
            return None
        if isinstance(raw, (list, tuple)) and raw and isinstance(raw[0], (list, tuple)):
            windows = list(raw)
        else:
            windows = [raw]
        if now is None:
            return tuple(windows[0])
        for start_t, end_t in windows:
            if float(start_t) <= now <= float(end_t):
                return float(start_t), float(end_t)
        return None

    # ------------------------------------------------------------- геометрия
    @staticmethod
    def _side_point(side, w, h):
        """Точка за границей экрана (margin) на заданной стороне."""
        if side == 'left':
            return (-_MARGIN, random.uniform(0.0, h))
        if side == 'right':
            return (w + _MARGIN, random.uniform(0.0, h))
        if side == 'top':
            return (random.uniform(0.0, w), h + _MARGIN)
        return (random.uniform(0.0, w), -_MARGIN)

    def _make_arc(self, w, h, cross_pt=None, side_in=None):
        """Квадратичная Безье (p0, p1, p2): старт и выход за экран.

        p0 находится за экраном на стороне side_in, p2 — за противоположной
        стороной. Если cross_pt задан, p1 подбирается так, чтобы дуга
        проходила через cross_pt ровно в середине полёта (u = 0.5):
            p1 = 2 * cross_pt - 0.5 * (p0 + p2)
        Возвращает (p0, p1, p2).
        """
        if side_in is None:
            side_in = random.choice(_SIDES)
        side_out = _OPPOSITE[side_in]
        p0 = self._side_point(side_in, w, h)
        p2 = self._side_point(side_out, w, h)
        if cross_pt is not None:
            cx, cy = cross_pt
            p1 = (2.0 * cx - 0.5 * (p0[0] + p2[0]),
                  2.0 * cy - 0.5 * (p0[1] + p2[1]))
        else:
            mx = 0.5 * (p0[0] + p2[0])
            my = 0.5 * (p0[1] + p2[1])
            dx = p2[0] - p0[0]
            dy = p2[1] - p0[1]
            length = math.hypot(dx, dy)
            if length > 0.0:
                nx, ny = -dy / length, dx / length
            else:
                nx, ny = 0.0, -1.0
            p1 = (mx + nx * (0.35 * h), my + ny * (0.35 * h))
        return (p0, p1, p2)

    # ------------------------------------------- дискретизированная траектория
    @staticmethod
    def _sample_uniform_path(p0, p1, p2, step_px=2.0, cross_pt=None):
        """Таблица точек дуги с равномерным шагом длины step_px.

        Строит квадратичную Безье, разбивая её на _BEZIER_SEGMENTS сегментов,
        накапливает длину ломаной и сохраняет список pts, где расстояние
        между соседними точками строго равно step_px (последняя точка — p2,
        общая длина — total_len).

        Если cross_pt передан, также возвращает cross_dist — длину пути
        до ближайшей к cross_pt точки таблицы.
        Возвращает (pts, total_len, cross_dist).
        """
        # 1) семплируем Безье на _BEZIER_SEGMENTS отрезках, накапливая длину
        samples = [(p0, 0.0)]           # (точка, накопленная длина до точки)
        prev = p0
        total = 0.0
        for k in range(1, _BEZIER_SEGMENTS + 1):
            u = k / _BEZIER_SEGMENTS
            om = 1.0 - u
            pt = (om * om * p0[0] + 2.0 * om * u * p1[0] + u * u * p2[0],
                  om * om * p0[1] + 2.0 * om * u * p1[1] + u * u * p2[1])
            total += math.hypot(pt[0] - prev[0], pt[1] - prev[1])
            samples.append((pt, total))
            prev = pt
        total_len = total

        # 2) прореживаем до точек с шагом строго step_px
        pts = [p0]
        lens = [0.0]                    # длина пути до точки pts[i]
        target = step_px
        si = 0
        eps = 1e-9
        while target < total_len - eps:
            while si + 1 < len(samples) and samples[si + 1][1] < target - eps:
                si += 1
            if si + 1 >= len(samples):
                break
            pa, la = samples[si]
            pb, lb = samples[si + 1]
            seg = lb - la
            if seg <= 0.0:
                si += 1
                continue
            t = (target - la) / seg
            if t < 0.0:
                t = 0.0
            elif t > 1.0:
                t = 1.0
            pts.append((pa[0] + t * (pb[0] - pa[0]),
                        pa[1] + t * (pb[1] - pa[1])))
            lens.append(target)
            target += step_px
        pts.append(p2)
        lens.append(total_len)

        # 3) опционально: длина пути до ближайшей к cross_pt точки
        cross_dist = None
        if cross_pt is not None:
            cx, cy = cross_pt
            best_i = 0
            best_d = math.hypot(pts[0][0] - cx, pts[0][1] - cy)
            for i in range(1, len(pts)):
                d = math.hypot(pts[i][0] - cx, pts[i][1] - cy)
                if d < best_d:
                    best_d = d
                    best_i = i
            cross_dist = lens[best_i]
        return pts, total_len, cross_dist

    @staticmethod
    def _pos_by_dist(pts, total_len, step_px, dist):
        """Позиция на траектории по пройденной дистанции dist (пиксели от старта).

        dist <= 0 -> pts[0] (ждёт за краем экрана),
        dist >= total_len -> pts[-1] (вышла за противоположный край),
        иначе линейная интерполяция между pts[idx] и pts[idx + 1]
        по остатку (dist % step_px) / step_px.
        """
        if dist <= 0.0:
            return pts[0]
        if dist >= total_len:
            return pts[-1]
        idx = int(dist // step_px)
        if idx >= len(pts) - 1:
            return pts[-1]
        frac = (dist % step_px) / step_px
        pa = pts[idx]
        pb = pts[idx + 1]
        return (pa[0] + frac * (pb[0] - pa[0]),
                pa[1] + frac * (pb[1] - pa[1]))

    def _make_path_fn(self, pts, total_len, born_t, speed=STREAM_SPEED):
        """Замыкание позиции сферы в момент now.

        dist = (now - born_t) * STREAM_SPEED, поэтому скорость каждой
        сферы строго равна STREAM_SPEED на всём протяжении пути.
        """
        step_px = _STEP_PX

        def fn(now):
            dist = (now - born_t) * speed
            return self._pos_by_dist(pts, total_len, step_px, dist)

        return fn

    # ----------------------------------------------------------- планирование
    def _schedule_row(self, pts, total_len, leader_born_t, row_len, step_dt=None):
        """Один ряд: лидер + row_len - 1 прицепом с фиксированным шагом.

        i-я сфера стартует на i * step_dt секунд позже лидера и едет по той
        же таблице pts. row_len — случайное число сфер в ряду (1..6).
        step_dt — готовый интервал между сферами (секунды); если не задан,
        вычисляется из STREAM_SPACING_PX / STREAM_SPEED.
        Возвращает момент, когда хвост ряда полностью улетает за экран.
        """
        scale = max(0.5, float(Window.height) / 600.0)
        speed = STREAM_SPEED * scale
        if step_dt is None:
            spacing = STREAM_SPACING_PX * scale
            step_dt = spacing / speed
        max_life = total_len / speed + 0.5
        mid_t = total_len / (2.0 * speed)
        for i in range(row_len):
            born_t = leader_born_t + i * step_dt
            self.queue.append({
                'spawn_t': born_t,
                'path_fn': self._make_path_fn(pts, total_len, born_t, speed),
                'hit_time': born_t + mid_t,
                'rise': mid_t,
                'max_life': max_life,
                'rgb': STREAM_STAR_RGB,
            })
        return leader_born_t + (row_len - 1) * step_dt + total_len / speed

    def _schedule_wave(self, t_now, w, h, beat_notes=None, tick_duration=None):
        """Одна волна: 2–4 скрещивающихся ряда в одной случайной точке.

        Все лидеры приходят в cross_pt одновременно. Углы касательных в
        cross_pt у любых двух рядов отличаются минимум на 45°. Все ряды
        волны имеют одинаковую случайную длину (1–6 сфер). Кольцо
        исчезает сразу после прохода последней сферы через cross_pt.
        При передаче beat_notes и tick_duration волна привязывается к битам
        сетки карты: пересечение лидеров сдвигается на ближайшую ноту, а
        шаг между сферами в ряду выравнивается под tick_duration
        (или tick_duration * 2).
        """
        scale = max(0.5, float(h) / 600.0)
        speed = STREAM_SPEED * scale
        spacing = STREAM_SPACING_PX * scale
        step_dt = spacing / speed
        step_px = _STEP_PX

        grid_shift = 0.0
        beat_times = None
        if beat_notes and tick_duration:
            g1 = float(tick_duration)
            g2 = g1 * 2.0
            c1 = round(step_dt / g1) * g1
            c2 = round(step_dt / g2) * g2
            step_dt = c1 if abs(c1 - step_dt) <= abs(c2 - step_dt) else c2
            if step_dt <= 0.0:
                step_dt = g1
            beat_times = [float(n.get('tick', 0)) * g1 for n in beat_notes]

        cross_pt = (random.uniform(0.20, 0.80) * w,
                    random.uniform(0.20, 0.80) * h)
        num_rows = random.randint(2, 4)
        row_len = random.randint(1, 6)

        min_angle = math.radians(45.0)
        max_attempts = 40

        def tangent_angle(p0, p2):
            """Направление движения в cross_pt (u = 0.5 дуги) = p2 - p0."""
            return math.atan2(p2[1] - p0[1], p2[0] - p0[0])

        def angle_diff(a, b):
            d = abs(a - b) % (2.0 * math.pi)
            return min(d, 2.0 * math.pi - d)

        rows = []  # (pts, total_len, cd, p0, p2)
        for _ in range(num_rows):
            placed = False
            for _ in range(max_attempts):
                side_in = random.choice(_SIDES)
                p0, p1, p2 = self._make_arc(w, h, cross_pt=cross_pt, side_in=side_in)
                ang = tangent_angle(p0, p2)
                if all(angle_diff(ang, tangent_angle(r[3], r[4])) >= min_angle
                       for r in rows):
                    pts, total_len, cd = self._sample_uniform_path(
                        p0, p1, p2, step_px, cross_pt=cross_pt)
                    rows.append((pts, total_len, cd, p0, p2))
                    placed = True
                    break
            if not placed:
                break  # оставить набранные 2–3 ряда

        if not rows:
            # Фолбэк: одиночный ряд (теоретически недостижим при num_rows >= 2).
            side_in = random.choice(_SIDES)
            p0, p1, p2 = self._make_arc(w, h, cross_pt=None, side_in=side_in)
            pts, total_len, _ = self._sample_uniform_path(p0, p1, p2, step_px)
            row_len = random.randint(1, 6)
            mid_idx = len(pts) // 2
            ring_x, ring_y = pts[mid_idx]
            mid_dist = total_len * 0.5

            # Базовое время прихода лидера в точку пересечения (кольцо).
            if self._target_first_cross_t is not None:
                first_pass_t = self._target_first_cross_t
            else:
                first_pass_t = t_now

            # Выравнивание по ближайшему биту (сдвиг не более одного тика).
            grid_shift = 0.0
            if beat_times:
                nearest = min(beat_times, key=lambda b: abs(b - first_pass_t))
                if abs(nearest - first_pass_t) <= tick_duration:
                    grid_shift = nearest - first_pass_t
                    first_pass_t = nearest

            # Ограничение снизу: лидер не рождается уже внутри экрана.
            min_first_pass_t = t_now + mid_dist / speed
            if first_pass_t < min_first_pass_t:
                first_pass_t = min_first_pass_t

            leader_born = first_pass_t - mid_dist / speed
            self._schedule_row(pts, total_len, leader_born, row_len, step_dt)

            tail_pass_t = first_pass_t + (row_len - 1) * step_dt
            self.wave_idx += 1
            self._target_first_cross_t = tail_pass_t + STREAM_WAVE_GAP
            max_travel_lead = mid_dist / speed
            self.next_wave_t = max(t_now, self._target_first_cross_t - max_travel_lead)
            self._rings.append({
                'x': ring_x,
                'y': ring_y,
                'start_t': first_pass_t - 0.50,
                'end_t': tail_pass_t,
            })
            return

        max_cd = max(r[2] for r in rows)

        # Базовое время прихода лидеров в точку пересечения.
        if self._target_first_cross_t is not None:
            first_cross_t = self._target_first_cross_t
        else:
            first_cross_t = t_now + max_cd / speed

        # Выравнивание по ближайшему биту (сдвиг не более одного тика).
        grid_shift = 0.0
        if beat_times:
            nearest = min(beat_times, key=lambda b: abs(b - first_cross_t))
            if abs(nearest - first_cross_t) <= tick_duration:
                grid_shift = nearest - first_cross_t
                first_cross_t = nearest

        # Ограничение снизу: лидеры не рождаются уже внутри экрана.
        min_first_cross_t = t_now + max_cd / speed
        if first_cross_t < min_first_cross_t:
            first_cross_t = min_first_cross_t

        # Лидеры всех рядов приходят в cross_pt одновременно:
        # leader_born_i = first_cross_t - cd_i / speed.
        for pts, total_len, cd, p0, p2 in rows:
            leader_born = first_cross_t - cd / speed
            self._schedule_row(pts, total_len, leader_born, row_len, step_dt)

        # Последняя сфера ряда проходит cross_pt.
        tail_cross_t = first_cross_t + (row_len - 1) * step_dt

        self.wave_idx += 1
        # Лидер следующей волны должен прилететь в кольцо ровно через
        # STREAM_WAVE_GAP (1.0 с) после хвоста текущей волны.
        self._target_first_cross_t = tail_cross_t + STREAM_WAVE_GAP
        # Следующая волна начинает вылетать с краёв с упреждением на
        # максимальное время подлёта от края экрана.
        max_travel_lead = max_cd / speed
        self.next_wave_t = max(t_now, self._target_first_cross_t - max_travel_lead)
        self._rings.append({
            'x': cross_pt[0],
            'y': cross_pt[1],
            'start_t': first_cross_t - 0.50,
            'end_t': tail_cross_t,
        })

    # ------------------------------------------------------------------- update
    def update(self, now, w, h, map_name, track_title, spawn_sphere_cb,
               beat_notes=None, tick_duration=None):
        """Планирует волны и спавнёт дозревшие элементы очереди.

        beat_notes — нота сетки карты (dict с ключом "tick"), tick_duration —
        секунд на тик. При передаче волны привязываются к битам карты в
        _schedule_wave. Возвращает True, пока фаза активна (внутри окна
        или очередь не пуста).
        """
        window = self._get_window(map_name, track_title, now)
        in_window = False
        if window is not None:
            start_t, end_t = window
            if start_t <= now <= end_t:
                in_window = True
                # Сброс таймера при входе в (новое) окно трека.
                if self.next_wave_t == 0.0 or self.next_wave_t < start_t:
                    self.next_wave_t = start_t
                    self._target_first_cross_t = None
                while self.next_wave_t <= now:
                    self._schedule_wave(now, w, h, beat_notes, tick_duration)

        ready = [item for item in self.queue if item['spawn_t'] <= now]
        self.queue = [item for item in self.queue if item['spawn_t'] > now]
        for item in ready:
            spawn_sphere_cb(item['path_fn'], item['hit_time'], item['rise'],
                            item['max_life'], item['rgb'])

        return in_window or bool(self.queue)

    def draw_rings(self, canvas, now):
        """Отрисовывает приглушённо-зелёные прицельные кольца в точках
        скрещивания рядов с плавным появлением (за первые 0.30 с) и
        плавным затуханием (за последние 0.35 с после tail_cross_t)."""
        from kivy.graphics import Color, Ellipse, Line
        from kivy.graphics.instructions import InstructionGroup

        # Создаём постоянную группу один раз и привязываем к текущему канвасу.
        if getattr(self, '_rings_group', None) is None:
            self._rings_group = InstructionGroup()
        if getattr(self, '_rings_canvas', None) is not canvas:
            old_canvas = getattr(self, '_rings_canvas', None)
            if old_canvas is not None:
                try:
                    old_canvas.remove(self._rings_group)
                except Exception:
                    pass
            canvas.add(self._rings_group)
            self._rings_canvas = canvas

        # Мгновенно стираем все предыдущие кольца с экрана.
        self._rings_group.clear()

        # Удаляем устаревшие маркеры.
        self._rings = [r for r in self._rings if now <= r['end_t']]
        if not self._rings:
            return

        fade_in = 0.25
        fade_out = 0.20
        radius = 42.0 * max(0.5, float(Window.height) / 600.0)
        for ring in self._rings:
            x, y = ring['x'], ring['y']
            start_t, end_t = ring['start_t'], ring['end_t']
            if now < start_t:
                continue
            if now < start_t + fade_in:
                alpha = (now - start_t) / fade_in
            elif now < end_t - fade_out:
                alpha = 1.0
            else:
                alpha = (end_t - now) / fade_out
            alpha = max(0.0, min(1.0, alpha))
            if alpha <= 0.0:
                continue
            # Тонкое внешнее кольцо — приглушённо-зелёный неон.
            self._rings_group.add(Color(0.20, 0.85, 0.45, 0.30 * alpha))
            self._rings_group.add(Line(circle=(x, y, radius), width=1.5))
