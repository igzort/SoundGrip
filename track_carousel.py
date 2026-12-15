# -*- coding: utf-8 -*-
"""
track_carousel — slidовый экран выбора мелодии SoundGrip.

Центральная неоновая карточка с названием трека, блоком выбора
сложности и статистикой прохождения; плавная слайдовая анимация
перелистывания вверх/вниз; колёсико мыши и клавиатура.
"""

from kivy.animation import Animation
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle, Line
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.widget import Widget
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.relativelayout import RelativeLayout

from progress_store import DIFF_ORDER, DIFF_CONFIG

COL_BG = (0.04, 0.08, 0.14, 0.88)
COL_BORDER = (0.15, 0.85, 1.0, 0.85)
DIFF_BORDER_COLORS = {
    'easy':   (0.15, 0.85, 1.00, 0.85),  # голубой
    'medium': (1.00, 0.85, 0.15, 0.90),  # жёлтый
    'hard':   (1.00, 0.22, 0.25, 0.90),  # красный
}
DIFF_BG_COLORS = {
    'easy':   (0.04, 0.08, 0.14, 0.88),  # тёмно-голубой
    'medium': (0.14, 0.11, 0.03, 0.88),  # тёмно-жёлтый
    'hard':   (0.15, 0.04, 0.05, 0.88),  # тёмно-красный
}
COL_TEXT = (1.0, 1.0, 1.0, 1.0)
COL_TEXT_MUTED = (0.72, 0.82, 0.92, 1.0)
COL_LOCK_OPEN = (0.5, 1.0, 0.7, 1.0)   # мягкий зелёный — открыто
COL_LOCK_CLOSED = (1.0, 0.6, 0.2, 1.0) # красно-оранжевый — закрыто
COL_PLAY_ON = (0.1, 0.95, 0.85, 1.0)
COL_PLAY_OFF = (0.26, 0.29, 0.38, 1.0)
_INNER_PAD = 18  # отступ внутреннего BoxLayout от краёв карточки


class TrackCarouselView(FloatLayout):
    """
    tracks        — список объектов Track
    progress      — экземпляр ProgressStore (может быть None)
    on_play(track)   — колбэк запуска трека
    on_difficulty(diff) — колбэк смены сложности
    initial_idx   — индекс выбранного трека при открытии
    """

    def __init__(self, tracks, progress, on_play, on_difficulty,
                 initial_idx=0, **kw):
        super().__init__(**kw)
        # Сам TrackCarouselView занимает весь экран и прижат к (0, 0)
        self.size_hint = (None, None)
        self.size = (Window.width, Window.height)
        self.pos = (0, 0)

        self.tracks = list(tracks)
        self.progress = progress
        if self.progress is None:
            from kivy.app import App
            from progress_store import ProgressStore
            app = App.get_running_app()
            self.progress = app.progress or ProgressStore()
        self.on_play = on_play or (lambda _t: None)
        self.on_difficulty = on_difficulty or (lambda _d: None)
        self.idx = 0
        if self.tracks:
            self.idx = max(0, min(initial_idx, len(self.tracks) - 1))
        self.diff = progress.get_difficulty() if progress is not None else 'easy'
        if self.diff not in DIFF_ORDER:
            self.diff = 'easy'
        self.stats = {'unlocked': False, 'attempts': 0,
                      'best_progress': 0, 'best_quality': 0, 'best_score': 0}
        self.card = None
        self.card_animating = False
        self.lbl_title = None
        self.lbl_diff = None
        self.lbl_lock = None
        self.lbl_attempts = None
        self.lbl_progress = None
        self.lbl_quality = None
        self.lbl_record = None
        self.btn_play = None
        self.btn_diff_l = None
        self.btn_diff_r = None
        self.btn_up = None
        self.btn_down = None
        self.inner_box = None
        self.card_bg_rect = None
        self.card_border_line = None
        self.card_border_color = None
        self._build_layout()
        self.refresh_card()
        self._update_arrows_visibility()
        # Пересчитывать геометрию карточки и стрел при любом изменении
        # размера/положения view — по реальным self.width / self.height,
        # а не по стартовым 800x600.
        self.bind(pos=self._relayout, size=self._relayout)
    def _build_layout(self):
        W = Window.width
        H = Window.height
        cx = W * 0.5

        # --- центральная карточка (RelativeLayout: (0, 0) — левый нижний угол
        #     карточки; фон и рамка всегда совпадают с ней, в т.ч. во время
        #     слайдовой анимации) -------------------------------------------
        card_w = min(W * 0.64, 540)
        card_h = max(H * 0.43, 280)
        card_x = cx - card_w * 0.5
        card_y = H * 0.48 - card_h * 0.5

        self.card = RelativeLayout(size=(card_w, card_h), size_hint=(None, None))
        self.card.pos = (card_x, card_y)
        self.add_widget(self.card)

        # Фон и рамка карточки — в локальных координатах карточки;
        # обновляются при изменении размера через bind(size=...)
        with self.card.canvas.before:
            self.card_bg_color = Color(*COL_BG)
            self.card_bg_rect = Rectangle(pos=(0, 0), size=self.card.size)
            self.card_border_color = Color(*COL_BORDER)
            self.card_border_line = Line(
                rectangle=(0, 0, self.card.width, self.card.height), width=1.4
            )

        self.card.bind(size=self._refresh_card_graphics)

        # Внутренний вертикальный BoxLayout — привязан к карточке
        self.inner_box = BoxLayout(
            orientation='vertical',
            size_hint=(None, None),
            size=(card_w - 36, card_h - 24),
            pos=(18, 12),
            spacing=6,
            padding=(0, 8, 0, 8),
        )
        self.card.bind(
            pos=lambda inst, val: setattr(self.inner_box, 'pos', (18, 12)),
            size=lambda inst, val: setattr(
                self.inner_box, 'size', (val[0] - 36, val[1] - 24)
            ),
        )
        self.card.add_widget(self.inner_box)

        # --- неоновые стрелочки-шевроны поверх карточки ------------------
        self.btn_up = self._build_arrow(up=True)
        self.btn_up.bind(on_press=lambda *a: self.step_track(-1))
        self.add_widget(self.btn_up)

        self.btn_down = self._build_arrow(up=False)
        self.btn_down.bind(on_press=lambda *a: self.step_track(+1))
        self.add_widget(self.btn_down)

        self.card.bind(pos=self._place_arrows, size=self._place_arrows)
        self._place_arrows()

        # --- Ряд 1: Номер и название трека (~16%) ---------------------
        self.lbl_title = Label(
            text='',
            font_size=22,
            color=COL_TEXT,
            bold=True,
            size_hint=(1, 0.16),
            halign='center',
            valign='middle',
        )
        self.lbl_title.bind(
            width=lambda inst, val: setattr(inst, 'text_size', (val, None))
        )
        self.inner_box.add_widget(self.lbl_title)

        # --- Ряд 2: Блок выбора сложности (~18%) ----------------------
        diff_row = BoxLayout(
            orientation='horizontal',
            size_hint=(1, 0.18),
            spacing=10,
        )
        btn_w = 44
        self.btn_diff_l = Button(
            text='<',
            width=btn_w,
            size_hint=(None, 1),
            background_normal='',
            background_color=COL_BORDER,
            color=COL_TEXT,
            bold=True,
            font_size=20,
        )
        self.btn_diff_l.bind(on_press=lambda *a: self.step_diff(-1))
        diff_row.add_widget(self.btn_diff_l)

        self.lbl_diff = Label(
            text='',
            font_size=20,
            color=COL_TEXT,
            bold=True,
            size_hint=(1, 1),
            halign='center',
            valign='middle',
        )
        self.lbl_diff.bind(
            width=lambda inst, val: setattr(inst, 'text_size', (val, None))
        )
        diff_row.add_widget(self.lbl_diff)

        self.btn_diff_r = Button(
            text='>',
            width=btn_w,
            size_hint=(None, 1),
            background_normal='',
            background_color=COL_BORDER,
            color=COL_TEXT,
            bold=True,
            font_size=20,
        )
        self.btn_diff_r.bind(on_press=lambda *a: self.step_diff(+1))
        diff_row.add_widget(self.btn_diff_r)

        self.inner_box.add_widget(diff_row)

        # --- Ряд 3: Статус разблокировки (~10%) -----------------------
        self.lbl_lock = Label(
            text='',
            font_size=15,
            color=COL_TEXT_MUTED,
            size_hint=(1, 0.10),
            halign='center',
            valign='middle',
        )
        self.lbl_lock.bind(
            width=lambda inst, val: setattr(inst, 'text_size', (val, None))
        )
        self.inner_box.add_widget(self.lbl_lock)

        # --- Ряд 4: Блок статистики (~34%, 4 компактные строки) -------
        stats_container = BoxLayout(
            orientation='vertical',
            size_hint=(1, 0.34),
            spacing=4,
        )
        self.lbl_attempts = Label(
            text='', font_size=16, color=COL_TEXT,
            size_hint=(1, 0.25), halign='center', valign='middle',
        )
        self.lbl_progress = Label(
            text='', font_size=16, color=COL_TEXT,
            size_hint=(1, 0.25), halign='center', valign='middle',
        )
        self.lbl_quality = Label(
            text='', font_size=16, color=COL_TEXT,
            size_hint=(1, 0.25), halign='center', valign='middle',
        )
        self.lbl_record = Label(
            text='', font_size=16, color=COL_TEXT,
            size_hint=(1, 0.25), halign='center', valign='middle',
        )
        for lbl in (self.lbl_attempts, self.lbl_progress,
                    self.lbl_quality, self.lbl_record):
            lbl.bind(
                width=lambda inst, val: setattr(inst, 'text_size', (val, None))
            )
            stats_container.add_widget(lbl)
        self.inner_box.add_widget(stats_container)

        # --- Ряд 5: Кнопка "ИГРАТЬ" (~18%, ширина 60% карточки) ------
        play_w = card_w * 0.60
        play_row = BoxLayout(
            orientation='horizontal',
            size_hint=(1, 0.18),
            spacing=0,
        )
        play_row.add_widget(Widget(size_hint_x=1))
        self.btn_play = Button(
            text='ИГРАТЬ',
            width=play_w,
            size_hint=(None, 1),
            background_normal='',
            background_color=COL_PLAY_ON,
            color=(0.05, 0.1, 0.15, 1),
            bold=True,
            font_size=20,
        )
        self.btn_play.bind(on_press=lambda *a: self.play_selected())
        play_row.add_widget(self.btn_play)
        play_row.add_widget(Widget(size_hint_x=1))
        self.inner_box.add_widget(play_row)

    def _build_arrow(self, up: bool):
        """Кликабельная неоновая стрелочка-шеврон без заливки (70x40).

        Шеврон перерисовывается привязкой к btn.center_x / btn.center_y
        (через btn.bind(pos=..., size=...)), поэтому визуальная стрелка и
        кликабельная область кнопки (70x40) совпадают на 100 %.
        """
        btn = Button(
            size=(70, 40),
            size_hint=(None, None),
            background_normal='',
            background_color=(0, 0, 0, 0),
        )

        btn._chevron_up = up
        btn.bind(pos=self._redraw_chevron, size=self._redraw_chevron)
        return btn

    def _redraw_chevron(self, btn, *_):
        """Перерисовать неоновый шеврон в актуальном центре кнопки.

        Читает btn.center_x / btn.center_y, поэтому стрелка всегда висит на
        самой кнопке, независимо от того, где она размещена на экране.
        """
        btn.canvas.clear()
        cx = btn.center_x
        cy = btn.center_y
        with btn.canvas:
            Color(0.15, 0.85, 1.0, 0.95)
            if getattr(btn, '_chevron_up', True):
                # стрелка вверх: неоновый стержень + галочка-наконечник
                Line(points=[cx, cy - 12, cx, cy + 10], width=2.2)
                Line(points=[cx - 10, cy + 1, cx, cy + 11, cx + 10, cy + 1],
                     width=2.2)
            else:
                # стрелка вниз: неоновый стержень + галочка-наконечник
                Line(points=[cx, cy + 12, cx, cy - 10], width=2.2)
                Line(points=[cx - 10, cy - 1, cx, cy - 11, cx + 10, cy - 1],
                     width=2.2)

    def _place_arrows(self, *_):
        """Стрелки перелистывания слева от центральной карточки.

        x = max(24.0, card.x - 76.0) — всегда левее карточки.
        btn_up (вверх): y = card.y + card.height * 0.64 (верхняя треть)
        btn_down (вниз): y = card.y + card.height * 0.24 (нижняя треть)
        """
        card_x, card_y = self.card.pos
        card_h = self.card.height
        x = max(24.0, card_x - 76.0)
        self.btn_up.pos = (x, card_y + card_h * 0.64)   # предыдущий трек
        self.btn_down.pos = (x, card_y + card_h * 0.24)   # следующий трек
        self._redraw_chevron(self.btn_up)
        self._redraw_chevron(self.btn_down)

    def _relayout(self, *args):
        """Пересчитать геометрию карточки и положение стрелок.

        View всегда прижат к актуальному размеру окна; геометрия карточки
        и стрелок считается от реальных Window.width / Window.height
        (а не от зафиксированных стартовых 800x600).
        """
        self.size = Window.size
        self.pos = (0, 0)
        W, H = Window.width, Window.height
        cx = W * 0.5
        card_w = min(W * 0.64, 540)
        card_h = max(H * 0.43, 280)
        self.card.size = (card_w, card_h)
        self.card.pos = (cx - card_w * 0.5, H * 0.48 - card_h * 0.5)
        self._place_arrows()
        self._refresh_card_graphics()
        # inner_box всегда в локальных координатах карточки;
        # фон/рамка — в локальных (0, 0) с размером self.card.size.
        self.inner_box.pos = (18, 12)
        self.inner_box.size = (self.card.width - 36, self.card.height - 24)

    def _refresh_card_graphics(self, *_):
        self.card_bg_rect.size = self.card.size
        bg_color = DIFF_BG_COLORS.get(self.diff, DIFF_BG_COLORS['easy'])
        if self.card_bg_color is not None:
            self.card_bg_color.rgba = bg_color
        border_color = DIFF_BORDER_COLORS.get(self.diff, DIFF_BORDER_COLORS['easy'])
        if self.card_border_color is not None:
            self.card_border_color.rgba = border_color
        self.card_border_line.rectangle = (
            0, 0, self.card.width, self.card.height
        )

    def _update_arrows_visibility(self):
        n = len(self.tracks)
        up_on = self.idx > 0
        down_on = self.idx < n - 1
        self.btn_up.disabled = not up_on
        self.btn_up.opacity = 1.0 if up_on else 0.0
        self.btn_down.disabled = not down_on
        self.btn_down.opacity = 1.0 if down_on else 0.0

    def refresh_card(self):
        if not self.tracks:
            self.lbl_title.text = 'треки не найдены'
            self.lbl_diff.text = ''
            self.lbl_lock.text = ''
            self.lbl_attempts.text = ''
            self.lbl_progress.text = ''
            self.lbl_quality.text = ''
            self.lbl_record.text = ''
            self.btn_play.background_color = COL_PLAY_OFF
            self.btn_play.disabled = True
            self.btn_play.opacity = 0.5
            return

        track = self.tracks[self.idx]
        track_key = (getattr(track, 'map_name', '') or getattr(track, 'title', '')).lower().replace('-', '_')
        if self.progress is not None:
            self.stats = self.progress.get_track_stats(track_key, self.diff)
        else:
            self.stats = {'unlocked': True, 'attempts': 0, 'best_progress': 0,
                          'best_quality': 0, 'best_score': 0}

        self.lbl_title.text = '%d / %d  •  %s' % (self.idx + 1, len(self.tracks),
                                                  track.title)
        dc = DIFF_CONFIG.get(self.diff, DIFF_CONFIG['easy'])
        self.lbl_diff.text = '%s (%.2f с)' % (dc['label'], dc['min_gap'])
        if self.stats['unlocked']:
            self.lbl_lock.text = 'ОТКРЫТО'
            self.lbl_lock.color = COL_LOCK_OPEN
        else:
            self.lbl_lock.text = 'ЗАКРЫТО: пройди предыдущую на 100%'
            self.lbl_lock.color = COL_LOCK_CLOSED
        # Статистика, статус ОТКРЫТО/ЗАКРЫТО и кнопка ИГРАТЬ
        self.refresh_stats()
        # Перерисовать неоновую рамку карточки, чтобы цвет менялся
        # мгновенно при переключении сложности или трека ('<', '>').
        self._refresh_card_graphics()

    def refresh_stats(self):
        """Перечитать статистику текущего трека и сложности и обновить надписи.

        Обновляет: Попытки, Прохождение, Качество, Рекорд, статус
        ОТКРЫТО/ЗАКРЫТО и кнопку ИГРАТЬ.
        """
        from progress_store import ProgressStore

        if not self.tracks:
            return
        track = self.tracks[self.idx]
        track_key = (getattr(track, 'map_name', '') or getattr(track, 'title', '')).lower().replace('-', '_')
        store = self.progress or ProgressStore()
        stats = store.get_track_stats(track_key, self.diff)
        self.stats = stats

        self.lbl_attempts.text = 'Попытки: %d' % self.stats['attempts']
        self.lbl_progress.text = 'Прохождение: %d%%' % self.stats['best_progress']
        self.lbl_quality.text = 'Качество: %d%%' % self.stats['best_quality']
        self.lbl_record.text = 'Рекорд: %d' % self.stats['best_score']

        if self.stats['unlocked']:
            self.lbl_lock.text = 'ОТКРЫТО'
            self.lbl_lock.color = COL_LOCK_OPEN
            self.btn_play.background_color = COL_PLAY_ON
            self.btn_play.disabled = False
            self.btn_play.opacity = 1.0
        else:
            self.lbl_lock.text = 'ЗАКРЫТО: пройди предыдущую на 100%'
            self.lbl_lock.color = COL_LOCK_CLOSED
            self.btn_play.background_color = COL_PLAY_OFF
            self.btn_play.disabled = True
            self.btn_play.opacity = 0.55

    def step_track(self, delta):
        if not self.tracks or self.card_animating:
            return
        n = len(self.tracks)
        if delta > 0 and self.idx >= n - 1:
            return
        if delta < 0 and self.idx <= 0:
            return
        self.card_animating = True
        card_h = self.card.height
        H = self.height
        card_x = (self.width - self.card.width) * 0.5
        card_y = H * 0.48 - card_h * 0.5

        if delta > 0:
            exit_y = H + 40
            enter_y = -card_h - 40
        else:
            exit_y = -card_h - 40
            enter_y = H + 40

        def on_exit(_anim, _widget):
            self.idx = self.idx + delta
            self.refresh_card()
            self._update_arrows_visibility()
            self.card.pos = (card_x, enter_y)
            anim_enter = Animation(pos=(card_x, card_y), d=0.22, t='out_cubic')

            def on_enter(_a, _w):
                self.card_animating = False
                self._relayout()
            anim_enter.bind(on_complete=on_enter)
            anim_enter.start(self.card)

        anim_exit = Animation(pos=(card_x, exit_y), d=0.20, t='out_cubic')
        anim_exit.bind(on_complete=on_exit)
        anim_exit.start(self.card)

    def step_diff(self, delta):
        if not DIFF_ORDER:
            return
        try:
            i = DIFF_ORDER.index(self.diff)
        except ValueError:
            i = 0
        i = (i + delta) % len(DIFF_ORDER)
        self.diff = DIFF_ORDER[i]
        self.refresh_card()
        self.on_difficulty(self.diff)

    def play_selected(self):
        if not self.tracks:
            return
        if not self.stats.get('unlocked', False):
            return
        self.on_play(self.tracks[self.idx])

    def on_touch_down(self, touch):
        if touch.button == 'scrolldown':
            self.step_track(+1)
            return True
        if touch.button == 'scrollup':
            self.step_track(-1)
            return True
        # Клик по области карточки текущего трека (актуальные координаты
        # после _relayout) — дочерние кнопки (сложность / ИГРАТЬ) отрабатываются
        # стандартной диспетчеризацией super().
        if self.card is not None and self.card.collide_point(touch.x, touch.y):
            return super().on_touch_down(touch)

        # Явная проверка клика мышью по неоновым стрелкам перелистывания:
        # хитбокс кнопки с запасом ±14 px, срабатывание только для
        # видимой (активной) стрелки.
        n = len(self.tracks)
        for btn, delta, ok in (
                (self.btn_up, -1, self.idx > 0),
                (self.btn_down, +1, self.idx < n - 1)):
            if btn is None or not ok or btn.opacity <= 0:
                continue
            bx, by = btn.pos
            bw, bh = btn.size
            if (bx - 14 <= touch.x <= bx + bw + 14 and
                    by - 14 <= touch.y <= by + bh + 14):
                self.step_track(delta)
                return True
        return super().on_touch_down(touch)


