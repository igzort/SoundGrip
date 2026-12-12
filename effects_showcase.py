# -*- coding: utf-8 -*-
"""Витрина эффектов (showcase): миксин для GameWidget."""

import random
from kivy.clock import Clock

from constants import *
from constants import _sc

from entities import FlySphere, figure_rgb


class EffectsShowcaseMixin:
    """Миксин: методы витрины эффектов (<Эффекты>: демо-фигуры star/cube/water)."""

    def enter_effects(self, kind=None):
        """РЎРєСЂР°РЅ <Р­С„С„РµРєС‚С‹>: С‡РёСЃС‚РѕРµ РїРѕР»Рµ РїРѕРґ РјРµРЅСЋ СЃ С‡РµРєР±РѕРєСЃР°РјРё.

        РџРѕР»Рµ Р°РєС‚РёРІРЅРѕ (state='effects'), РЅРѕ С„РёРіСѓСЂС‹-РќРћРўР« РЅРµ СЃРїР°РІРЅСЏС‚СЃСЏ --
        Р·РґРµСЃСЊ Р¶РёРІСѓС‚ РўР Р РґРµРјРѕ-С„РёРіСѓСЂС‹ (star/cube/water).

        kind -- 'star' | 'cube' | 'water' | 'both' | None.
        Р•СЃР»Рё None -- РёСЃРїРѕР»СЊР·СѓРµС‚СЃСЏ 'star'.
        """
        self.stop_playback()
        self._sound = None
        self._fx_clock = 0.0
        self._cur_now = None
        self._last_mouse = None
        self._touches.clear()
        self._idx = 0
        self._map_notes = []
        self.map_data = {'duration': 3.0}
        self.map_name = 'Р­Р¤Р¤Р•РљРўР«'
        self.state = 'effects'
        self._clear_demo()
        if kind == 'neutron':
            self.spawn_demo('neutron')
        else:
            for k in ('star', 'cube', 'water'):
                self.spawn_demo(k)
        self._fx_kind = kind if kind in ('star', 'cube', 'water', 'neutron') else 'star'
        self._force_figure = self._fx_kind
        active = self._fx_kind
        Clock.schedule_once(lambda _dt: self.spawn_demo(active), 0.1)

    def exit_effects(self):
        """РџРѕРєРёРЅСѓС‚СЊ РЎРєСЂР°РЅ <Р­С„С„РµРєС‚С‹>: СѓР±СЂР°С‚СЊ РґРµРјРѕ Рё РІРµСЂРЅСѓС‚СЊ РїРѕР»Рµ РІ ready."""
        self._force_figure = None
        self._clear_demo()
        self.stop_playback()

    def _clear_demo(self):
        """РЈРґР°Р»РёС‚СЊ РІСЃРµ РґРµРјРѕ-С„РёРіСѓСЂС‹ РІРёС‚СЂРёРЅС‹."""
        for s in list(self._demos.values()):
            self._remove(s)
        self._demos.clear()

    def spawn_demo(self, kind):
        """РџРѕРєР°Р·Р°С‚СЊ/РїРµСЂРµРјРµСЃС‚РёС‚СЊ РґРµРјРѕ-С„РёРіСѓСЂСѓ kind.

        kind: 'star' | 'cube' | 'water'.
        """
        if kind not in ('star', 'cube', 'water', 'neutron'):
            kind = 'star'
        if kind in self._demos:
            self._remove(self._demos[kind])
        w = self.width if self.width > 100 else 800
        h = self.height if self.height > 100 else 600
        if kind == 'neutron':
            # живая демо-модель нейтронной звезды справа на витрине
            px = w * 0.75
            py = h * 0.5
            s = FlySphere(px, py, 0.0, 1.0, 0.0, kind='kick',
                          screen_w=w, screen_h=h, figure='star',
                          rgb=figure_rgb('star', self._fx_clock),
                          is_neutron=True, pin=(px, py))
        else:
            idx = ('star', 'cube', 'water').index(kind)
            py = h * 0.5 + 4 * 24.0 - idx * 56.0
            if self._in_scale_mode and kind == 'star':
                py = h * 0.52
            px = w * 0.75
            s = FlySphere(px, py, 0.0, 1.0, 0.0, kind='kick',
                          screen_w=w, screen_h=h, figure=kind,
                          rgb=figure_rgb(kind, self._fx_clock), pin=(px, py))
        self._demos[kind] = s
        self._active.append(s)
        self.add_widget(s)
        self._fx_kind = kind
        self._force_figure = kind
        print('[FX] РІРёС‚СЂРёРЅР°: РґРµРјРѕ %s РІ (%.0f, %.0f)' % (kind, px, py))

    def toggle_shape(self, kind):
        """Р“Р°Р»РѕС‡РєР°: РґРѕР±Р°РІРёС‚СЊ/СѓР±СЂР°С‚СЊ С„РёРіСѓСЂСѓ active_shapes."""
        if kind not in ('star', 'cube', 'water'):
            return
        if kind in self.active_shapes:
            self.active_shapes.remove(kind)
        else:
            self.active_shapes.append(kind)
        print('[FX] Р°РєС‚РёРІРЅС‹Рµ С„РёРіСѓСЂС‹: %s' % ', '.join(self.active_shapes)
              or '(РЅРµС‚)')

    def set_shape_active(self, kind, active):
        """РЇРІРЅРѕРµ РІРєР»/РІС‹РєР» С„РёРіСѓСЂС‹ active."""
        if kind not in ('star', 'cube', 'water'):
            return
        active = bool(active)
        has = kind in self.active_shapes
        if active == has:
            return
        if active:
            self.active_shapes.append(kind)
        else:
            self.active_shapes.remove(kind)
        print('[FX] Р°РєС‚РёРІРЅС‹Рµ С„РёРіСѓСЂС‹: %s' % ', '.join(self.active_shapes)
              or '(РЅРµС‚)')

    def select_all_shapes(self):
        """РєРЅРѕРїРєР° <Р’С‹Р±СЂР°С‚СЊ>: РІРєР»СЋС‡РёС‚СЊ active_shapes."""
        self.active_shapes = ['star', 'cube', 'water']
        print('[FX] РІС‹Р±СЂР°РЅС‹ РІСЃРµ С„РёРіСѓСЂС‹')

    def _effects_autoslice(self, now):
        """Р’ РІРёС‚СЂРёРЅРµ С„РёРіСѓСЂС‹ РќР• (заглушка)."""
        return

    def show_effects(self, kind='both'):
        """РћР±СЂР°С‚РЅР°СЏ РїСЂР°РІР°РµС‚: enter_effects + spawn_demo."""
        self.enter_effects(kind)
        if kind in ('star', 'cube', 'water'):
            self.spawn_demo(kind)

    def _hint_text(self):
        if self.state == 'ready':
            if self._arm_text:
                return self._arm_text
            return ('%s\nРєР»РёРє / РџСЂРѕР±РµР» -- РЅР°С‡Р°С‚СЊ   Esc -- РјРµРЅСЋ'
                    % (self.track_title or self.map_name))
        if self.state == 'effects':
            return ''
        if self.state == 'paused':
            return 'РџРђРЈР—Рђ\nРєР»РёРє / РџСЂРѕР±РµР» -- РїСЂРѕРґРѕР»Р¶РёС‚СЊ   Esc -- РІ РјРµРЅСЋ'
        if self.state == 'ended':
            return ''
        return ''