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

STREAM_WINDOWS = {'blue-marine': (32.0, 42.0), 'blue_marine': (32.0, 42.0)}
STREAM_SPEED = 315.0        # постоянная скорость лидера и всего ряда (пикселей в секунду)
STREAM_SPACING_PX = 80.0    # фиксированное расстояние между соседними сферами в ряду (пиксели)
STREAM_WAVE_GAP = 0.75      # пауза после улёта хвоста волны до старта следующей волны (секунды)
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
        self._rings = []
        group = getattr(self, '_rings_group', None)
        if group is not None:
            group.clear()

    # ------------------------------------------------------------------ окно
    def _get_window(self, map_name, track_title):
        """Вернёт (start_t, end_t) для трека или None, если поток не активен."""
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
        for name in candidates:
            if name in STREAM_WINDOWS:
                return STREAM_WINDOWS[name]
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

    def _make_path_fn(self, pts, total_len, born_t):
        """Замыкание позиции сферы в момент now.

        dist = (now - born_t) * STREAM_SPEED, поэтому скорость каждой
        сферы строго равна STREAM_SPEED на всём протяжении пути.
        """
        step_px = _STEP_PX

        def fn(now):
            dist = (now - born_t) * STREAM_SPEED
            return self._pos_by_dist(pts, total_len, step_px, dist)

        return fn

    # ----------------------------------------------------------- планирование
    def _schedule_row(self, pts, total_len, leader_born_t, row_len):
        """Один ряд: лидер + row_len - 1 прицепом с фиксированным шагом.

        i-я сфера стартует на i * (STREAM_SPACING_PX / STREAM_SPEED)
        секунд позже лидера и едет по той же таблице pts.
        row_len — случайное число сфер в ряду (3..8).
        Возвращает момент, когда хвост ряда полностью улетает за экран.
        """
        step_dt = STREAM_SPACING_PX / STREAM_SPEED
        max_life = total_len / STREAM_SPEED + 0.5
        mid_t = total_len / (2.0 * STREAM_SPEED)
        for i in range(row_len):
            born_t = leader_born_t + i * step_dt
            self.queue.append({
                'spawn_t': born_t,
                'path_fn': self._make_path_fn(pts, total_len, born_t),
                'hit_time': born_t + mid_t,
                'rise': mid_t,
                'max_life': max_life,
                'rgb': STREAM_STAR_RGB,
            })
        return leader_born_t + (row_len - 1) * step_dt + total_len / STREAM_SPEED

    def _schedule_wave(self, t_now, w, h):
        """Одна волна: одиночный ряд или двойной скрещивающийся ряд.

        Тип волны выбирается случайно. Количество сфер в каждом ряду —
        случайно от 3 до 8. Кольцо исчезает сразу после прохода последней
        сферы через точку кольца (середина траектории для単行,
        точка скрещивания для двойной волны).
        """
        step_px = _STEP_PX
        step_dt = STREAM_SPACING_PX / STREAM_SPEED

        # Случайный тип волны: одиночный ряд или двойной скрещивающийся ряд
        wave_type = random.choice(('single', 'double'))

        if wave_type == 'single':
            # --- одиночный ряд ------------------------------------------------
            side_in = random.choice(_SIDES)
            p0, p1, p2 = self._make_arc(w, h, cross_pt=None, side_in=side_in)
            pts, total_len, _ = self._sample_uniform_path(p0, p1, p2, step_px)
            row_len = random.randint(3, 8)

            leader_born = t_now
            self._schedule_row(pts, total_len, leader_born, row_len)

            # Кольцо в середине траектории
            mid_idx = len(pts) // 2
            ring_x, ring_y = pts[mid_idx]
            mid_dist = total_len * 0.5
            first_pass_t = leader_born + mid_dist / STREAM_SPEED
            tail_pass_t = leader_born + (row_len - 1) * step_dt + mid_dist / STREAM_SPEED

            self.wave_idx += 1
            self.next_wave_t = tail_pass_t
            self._rings.append({
                'x': ring_x,
                'y': ring_y,
                'start_t': first_pass_t - 0.50,
                'end_t': tail_pass_t,
            })
        else:
            # --- двойной скрещивающийся ряд -----------------------------------
            cross_pt = (random.uniform(0.32, 0.68) * w,
                        random.uniform(0.32, 0.68) * h)
            side_a = random.choice(_SIDES)
            side_b = random.choice([s for s in _SIDES if s != side_a])
            p0a, p1a, p2a = self._make_arc(w, h, cross_pt=cross_pt, side_in=side_a)
            p0b, p1b, p2b = self._make_arc(w, h, cross_pt=cross_pt, side_in=side_b)
            pts_a, len_a, cd_a = self._sample_uniform_path(
                p0a, p1a, p2a, step_px, cross_pt=cross_pt)
            pts_b, len_b, cd_b = self._sample_uniform_path(
                p0b, p1b, p2b, step_px, cross_pt=cross_pt)

            row_len_a = random.randint(3, 8)
            row_len_b = random.randint(3, 8)

            # Оба лидера (i = 0) обязаны прийти в cross_pt одновременно:
            #   cd_a / STREAM_SPEED + leader1_born == cd_b / STREAM_SPEED + leader2_born
            leader1_born = t_now
            leader2_born = t_now + (cd_a - cd_b) / STREAM_SPEED

            self._schedule_row(pts_a, len_a, leader1_born, row_len_a)
            self._schedule_row(pts_b, len_b, leader2_born, row_len_b)

            self.wave_idx += 1
            # Момент прилёта первого шара (лидера) в точку пересечения.
            first_cross_t = leader1_born + (cd_a / STREAM_SPEED)
            # Последняя сфера каждого ряда проходит точку скрещивания cross_pt.
            tail_cross_t_a = first_cross_t + (row_len_a - 1) * step_dt
            tail_cross_t_b = leader2_born + (cd_b / STREAM_SPEED) + (row_len_b - 1) * step_dt
            tail_cross_t = max(tail_cross_t_a, tail_cross_t_b)
            # Следующая волна начинается в момент прохода последней сферы
            # через зелёное кольцо.
            self.next_wave_t = tail_cross_t
            # Маркер прицельного кольца в точке пересечения рядов.
            self._rings.append({
                'x': cross_pt[0],
                'y': cross_pt[1],
                'start_t': first_cross_t - 0.50,
                'end_t': tail_cross_t,
            })

    # ------------------------------------------------------------------- update
    def update(self, now, w, h, map_name, track_title, spawn_sphere_cb):
        """Планирует волны и спавнёт дозревшие элементы очереди.

        Возвращает True, пока фаза активна (внутри окна или очередь не пуста).
        """
        window = self._get_window(map_name, track_title)
        in_window = False
        if window is not None:
            start_t, end_t = window
            if start_t <= now <= end_t:
                in_window = True
                if self.next_wave_t == 0.0:
                    self.next_wave_t = start_t
                while self.next_wave_t <= now:
                    self._schedule_wave(now, w, h)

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
        radius = 49.0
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
