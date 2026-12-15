# -*- coding: utf-8 -*-
"""Миксин управления аудио и паузой для GameWidget (вынесен из main.py)."""

import os
import sys
import time

from kivy.app import App
from kivy.clock import Clock

from kivy.core.window import Window
from kivy.utils import platform

from constants import *
from constants import _sc

from android_audio import _AndroidMediaPlayerSound

from game_ui import PauseMenu

import tracks as tracklib

from progress_store import DIFF_CONFIG


class GameAudioPauseMixin:
    """Аудио- и пауза-логика игрового виджета GameWidget."""

    def _audio_load(self, path):
        """Р—Р°РіСЂСѓР·РёС‚СЊ С‚СЂРµРє С‡РµСЂРµР· Kivy SoundLoader (РџРљ) РёР»Рё AndroidMediaPlayer (Android).

        Р”Р»РёС‚РµР»СЊРЅРѕСЃС‚СЊ Р±РµСЂС‘Рј РёР· sound.length, С‡С‚РѕР±С‹ РЅРµ РґРѕРІРµСЂСЏС‚СЊ Р±РёС‚РѕР№ РєР°СЂС‚Рµ JSON.
        РћРїСЂРµРґРµР»СЏРµС‚, РїРѕРґРґРµСЂР¶РёРІР°РµС‚ Р»Рё С‚РµРєСѓС‰РёР№ Р°СѓРґРёРѕ-РїСЂРѕРІР°Р№РґРµСЂ seek()
        (ffpyplayer вЂ” РґР°, SDL2 РґР»СЏ mp3 вЂ” РЅРµС‚).
        РќР° Android РёСЃРїРѕР»СЊР·СѓРµС‚СЃСЏ РЅР°С‚РёРІРЅС‹Р№ MediaPlayer, РєРѕС‚РѕСЂС‹Р№ РєРѕСЂСЂРµРєС‚РЅРѕ
        РїРѕРґРґРµСЂР¶РёРІР°РµС‚ pause()/start() Р±РµР· СЃР±СЂРѕСЃР° РїРѕР·РёС†РёРё С‚СЂРµРєР°.
        """
        self._song_path = path
        self._sound = None
        self._seek_supported = False
        self._is_android_mp = False

        if platform == 'android':
            try:
                self._sound = _AndroidMediaPlayerSound(path)
                self._seek_supported = True
                self._is_android_mp = True
                self.real_duration = float(self._sound.length)
                self.set_volume(self.volume)
                print('[SoundGrip] Р·РІСѓРє: AndroidMediaPlayer -- (%s)' % os.path.basename(path))
                return
            except Exception as e:
                print('[SoundGrip] AndroidMediaPlayer РЅРµРґРѕСЃС‚СѓРїРµРЅ (%s), fallback РЅР° SoundLoader' % e)
                self._sound = None

        if platform != 'android':
            from audio_engine import load_pc_sound
            self._sound = load_pc_sound(path, channel_idx=1) if path else None
        else:
            from kivy.core.audio import SoundLoader
            self._sound = SoundLoader.load(path) if path else None
        if self._sound is not None:
            # fffpyplayer СЂРµРіРёСЃС‚СЂРёСЂСѓРµС‚СЃСЏ РІ SoundLoader, РїРѕСЌС‚РѕРјСѓ РµСЃР»Рё РѕРЅ
            # СѓСЃС‚Р°РЅРѕРІР»РµРЅ, SoundLoader.load() РІРµСЂРЅС‘С‚ SoundFFPy РґР»СЏ РїРѕРґРґРµСЂР¶РёРІР°РµРјС‹С…
            # С„РѕСЂРјР°С‚РѕРІ. SDL2 РЅРµ РїРѕРґРґРµСЂР¶РёРІР°РµС‚ seek РґР»СЏ mp3.
            self._seek_supported = type(self._sound).__name__ == 'SoundFFPy'
            try:
                self._sound.volume = float(getattr(self, 'volume', 0.8))
            except Exception:
                pass
            try:
                self.real_duration = float(self._sound.length)
            except Exception:                       # noqa: BLE001
                self.real_duration = float(
                    self.map_data.get('duration') or 0.0)
            self.set_volume(self.volume)
            prov = type(self._sound).__name__
            print('[SoundGrip] Р·РІСѓРє: %s -- (%s)' % (prov, os.path.basename(path)))
            if not self._seek_supported and path.lower().endswith('.mp3'):
                print('[WARN] MP3 Р±РµР· fffpyplayer: seek() РЅРµ РїРµСЂРµРјР°С‚С‹РІР°РµС‚ ' \
                      '(SDL2 РѕРіСЂР°РЅРёС‡РµРЅРёРµ). РџСЂРё РїР°СѓР·Рµ/СЂРµР·СЋРјРµ С‚СЂРµРє СЃР±СЂРѕСЃРёС‚СЃСЏ РІ 0.0. ' \
                      'Р РµС€РµРЅРёРµ: СѓСЃС‚Р°РЅРѕРІРёС‚СЊ fffpyplayer РёР»Рё РєРѕРЅРІРµСЂС‚РёСЂРѕРІР°С‚СЊ С‚СЂРµРє РІ WAV.')
        else:
            self.real_duration = float(
                self.map_data.get('duration') or 0.0)
            print('[SoundGrip] С‚СЂРµРє РЅРµ Р·Р°РіСЂСѓР·РёР»СЃСЏ -- РёРіСЂР°РµРј РїРѕ С‚Р°Р№РјРµСЂСѓ (Р±РµР· Р·РІСѓРєР°)')

    def _audio_pause(self):
        """РџР°СѓР·Р°: СЃРѕС…СЂР°РЅСЏРµРј РїРѕР·РёС†РёСЋ Рё РїСЂРёРѕСЃС‚Р°РЅР°РІР»РёРІР°РµС‚ Р·РІСѓРє (Р±РµР· РІС‹РіСЂСѓР·РєРё РёР· РїР°РјСЏС‚Рё).

        РќР° Android (MediaPlayer) РІС‹Р·С‹РІР°РµС‚СЃСЏ pause() вЂ” РїРѕР·РёС†РёСЏ СЃРѕС…СЂР°РЅСЏРµС‚СЃСЏ С‚РѕС‡РЅРѕ,
        РІ РѕС‚Р»РёС‡РёРµ РѕС‚ stop() Сѓ SoundSDL2, РєРѕС‚РѕСЂС‹Р№ СЃР±СЂР°СЃС‹РІР°РµС‚ MP3 РІ 0.0.
        """
        if self._sound is not None:
            try:
                pos = self._sound.get_pos() if (self._sound and self._sound.get_pos() is not None and self._sound.get_pos() > 0.0) else getattr(self, 'game_time', 0.0)
            except Exception:                   # noqa: BLE001
                pos = getattr(self, 'game_time', 0.0)
            self._paused_audio_pos = float(pos)
            self._paused_pos = self._paused_audio_pos  # game_time / audio_now РѕС‚С‚Р°Р»РєРёРІР°СЋС‚СЃСЏ РѕС‚ _paused_pos
            if hasattr(self._sound, 'pause'):
                # РќР°С‚РёРІРЅС‹Р№ MediaPlayer (Android): pause() Р·Р°РјРѕСЂР°Р¶РёРІР°РµС‚ РІРѕСЃРїСЂРѕРёР·РІРµРґРµРЅРёРµ
                # РЅР° С‚РµРєСѓС‰РµР№ РїРѕР·РёС†РёРё, stop() РЅРµ РЅСѓР¶РµРЅ.
                self._sound.pause()
            else:
                try:
                    self._sound.stop()
                except Exception:                   # noqa: BLE001
                    pass
            print('[SoundGrip] РїР°СѓР·Р° РЅР° %.2f СЃРµРє (%s)' % (self._paused_audio_pos, type(self._sound).__name__))
        else:
            self._paused_audio_pos = float(getattr(self, 'game_time', 0.0))
            self._paused_pos = self._paused_audio_pos

    def _audio_unpause(self):
        """РџСЂРѕРґРѕР»Р¶РёС‚СЊ С‚СЂРµРє СЃ С‚РѕР№ Р¶Рµ СЃРµРєСѓРЅРґС‹ (Р±РµР· РїРµСЂРµР·Р°РіСЂСѓР·РєРё С„Р°Р№Р»Р° СЃ РґРёСЃРєР°).

        РќР° Android (MediaPlayer) pause() СЃРѕС…СЂР°РЅРёР» РїРѕР·РёС†РёСЋ вЂ” РґРѕСЃС‚Р°С‚РѕС‡РЅРѕ play().
        РќР° РџРљ (Kivy Sound) РїРѕСЃР»Рµ stop() РїРѕР·РёС†РёСЏ СЃР±СЂРѕС€РµРЅР° вЂ” РЅСѓР¶РµРЅ seek().
        """
        if self._song_path is None:
            return False
        try:
            if self._sound is None:
                if platform != 'android':
                    from audio_engine import load_pc_sound
                    self._sound = load_pc_sound(self._song_path, channel_idx=1)
                else:
                    self._sound = SoundLoader.load(self._song_path)
            if self._sound is not None:
                self.set_volume(self.volume)
                if hasattr(self._sound, 'pause'):
                    # РќР°С‚РёРІРЅС‹Р№ MediaPlayer (Android): РїРѕР·РёС†РёСЏ СЃРѕС…СЂР°РЅРµРЅР° pause(),
                    # РїСЂРѕСЃС‚Рѕ РїСЂРѕРґРѕР»Р¶Р°РµРј РІРѕСЃРїСЂРѕРёР·РІРµРґРµРЅРёРµ СЃ С‚РѕР№ Р¶Рµ СЃРµРєСѓРЅРґС‹.
                    self._sound.play()
                else:
                    # Kivy Sound: РїРѕСЃР»Рµ stop() РїРѕР·РёС†РёСЏ СЃР±СЂРѕСЃРёР»Р°СЃСЊ вЂ” РїРµСЂРµРјР°С‚С‹РІР°РµРј.
                    self._sound.play()
                    self._sound.seek(self._paused_audio_pos)
                    Clock.schedule_once(
                        lambda dt: self._sound.seek(self._paused_audio_pos) if self._sound else None, 0.06)
            self._resume_sync_t = 2.0
            return True
        except Exception:                       # noqa: BLE001
            return False

    def _do_seek_after_play(self):
        """РџРµСЂРµРјРѕС‚РєР° РїРѕСЃР»Рµ РёРЅРёС†РёР°Р»РёР·Р°С†РёРё Р°СѓРґРёРѕ-Р±СѓС„РµСЂР° SDL2/ffpyplayer."""
        if self._sound is not None:
            try:
                self._sound.seek(self._paused_pos)
                self._sound.volume = self.volume
                fact = self._sound.get_pos()
                print(f'[RESUME] РїРµСЂРµРјРѕС‚РєР° РЅР° {self._paused_pos:.2f} СЃРµРє, С„Р°РєС‚={fact:.2f}')
                if not self._seek_supported and abs(fact - self._paused_pos) > 0.5:
                    print('[WARN] Seek РЅРµ СЃСЂР°Р±РѕС‚Р°Р» С‚РѕС‡РЅРѕ (С„Р°РєС‚РёС‡РµСЃРєРё %.2f РІРјРµСЃС‚Рѕ %.2f). '
                          'MP3 С‡РµСЂРµР· SDL2 РЅРµ РїРѕРґРґРµСЂР¶РёРІР°РµС‚ seek. '
                          'РЈСЃС‚Р°РЅРѕРІРёС‚Рµ fffpyplayer РёР»Рё РёСЃРїРѕР»СЊР·СѓР№С‚Рµ WAV.' % (fact, self._paused_pos))
            except Exception:                   # noqa: BLE001
                pass

    # --- С‚СЂРµРє -------------------------------------------------------------------
    def load_track(self, track):
        """Р’С‹Р±СЂР°С‚СЊ С‚СЂРµРє: РєР°СЂС‚Р° РЅРѕС‚ + Р·РІСѓРє + РґР»РёС‚РµР»СЊРЅРѕСЃС‚СЊ.

        track -- РёР· РјРµРЅСЋ <Р’С‹Р±РѕСЂ РјРµР»РѕРґРёРё>. Р‘РµР· РЅРµРіРѕ Р±РµСЂС‘Рј РєР°СЂС‚Сѓ РїРѕ РёРјРµРЅРё
        (python main.py --map=backinblack) СЃ WAV РёР· SONGS.
        """
        self._close_all_menus()
        # Модульные функции load_map / _map_from_argv / _sound_path_for живут в main.py;
        # импортируем их лениво, чтобы не создать циклический импорт при загрузке модуля.
        from main import load_map, _map_from_argv, _sound_path_for

        self._stop_sound()
        self._sound = None
        self.track = track
        if track is None:
            name = self.map_name or _map_from_argv()
            self.map_data = load_map(name)
            self.map_name = name
            self.track_title = name
            song_path = _sound_path_for(name)
        else:
            data = track.load_map()
            # РєР°СЂС‚С‹ РЅРµС‚ (РЅРµ СЃРѕР±СЂР°Р»Р°СЃСЊ) -- РёРіСЂР°РµРј РїРѕ Р·Р°РїР°СЃРЅРѕР№, Р±РµР· Р°РЅР°Р»РёР·Р°
            self.map_data = data or tracklib.demo_map(track.map_name)
            self.map_name = track.map_name
            self.track_title = track.title
            song_path = track.path
        self._map_notes = self.map_data.get('notes', [])
        # --- Р”РРќРђРњРР§Р•РЎРљРР™ BPM РёР· РјРµС‚Р°РґР°РЅРЅС‹С… РєР°СЂС‚С‹ ---------------------------
        self.bpm = float(self.map_data.get('bpm', 162.35))
        if not self.bpm or self.bpm <= 0:
            self.bpm = 162.35  # РґРµС„РѕР»С‚ СЃРїР°СЃРµРЅРёСЏ РїСЂРё Р±РёС‚РѕРј JSON
        self.beat_duration = 60.0 / self.bpm
        self.tick_duration = self.beat_duration / 2.0
        # Р—Р°С‰РёС‚Р° РѕС‚ РґРµР»РµРЅРёСЏ РЅР° РЅРѕР»СЊ РїРµСЂРµРґ РєРѕРЅРІРµСЂС‚Р°С†РёРµР№ РЅРѕС‚
        if not getattr(self, 'tick_duration', 0) or self.tick_duration == 0:
            self.bpm = 162.35
            self.beat_duration = 60.0 / self.bpm
            self.tick_duration = self.beat_duration / 2.0
        # РљРѕРЅРІРµСЂС‚РёСЂСѓРµРј РЅРѕС‚С‹ РІ tick-based СЃРµС‚РєСѓ СЃ Р·Р°С‰РёС‚РѕР№ С‚РёРїРѕРІ РґР°РЅРЅС‹С…
        self.level_notes = []
        # --- РРќРўР•Р›Р›Р•РљРўРЈРђР›Р¬РќР«Р™ Р¤РР›Р¬РўР : РњР•Р›РћР”РРЇ РџР•Р Р’РћР™ -----------------------
        # Track notes by kind: 'melody' for leading melody, 'kick'/ 'snare' for rhythm
        # During melody intervals, only keep melody notes
        # When melody goes silent for 1.5-2s, allow rhythm section
        # When melody returns, mute bass again
        self._melody_silent_until = 0.0          # when melody went silent
        self._melody_active = False              # is melody currently active
        self._melody_timeout = 1.8               # seconds until rhythm allowed

        for note in self._map_notes:
            try:
                t = float(note.get('t', 0.0))
                # Р•СЃР»Рё РєР°СЂС‚Р° СЃС‚Р°СЂР°СЏ (РІ СЃРµРєСѓРЅРґР°С…), РїРµСЂРµРІРѕРґРёРј РІ С‚РёРєРё.
                # Р•СЃР»Рё СѓР¶Рµ РЅРѕРІР°СЏ вЂ” Р±РµСЂРµРј РіРѕС‚РѕРІС‹Р№ 'tick'
                tick_val = note.get('tick', t / self.tick_duration)
                note_data = {
                    'tick': float(tick_val),
                    't': t,
                    'kind': note.get('kind', 'onset'),
                }
                # Apply melody-first filter
                note_kind = note_data['kind']
                # Check if this is a melody note
                is_melody = note_kind in ('melody', 'onset')

                if is_melody:
                    # Melody note - always include, reset silent timer
                    self.level_notes.append(note_data)
                    self._melody_active = True
                    self._melody_silent_until = 0.0
                else:
                    # Rhythm note (kick, snare, etc.)
                    if self._melody_active:
                        # Melody is active - include rhythm notes but they'll
                        # be filtered during spawning based on melody status
                        self.level_notes.append(note_data)
                    else:
                        # Melody is not active, include rhythm notes
                        self.level_notes.append(note_data)

            except Exception as e:
                print('[ERROR] РћС€РёР±РєР° РїР°СЂСЃРёРЅРіР° РЅРѕС‚С‹: %s' % e)
        # Отфильтровать сетку нот по минимальному интервалу (зависит от сложности),
        # чтобы один JSON-файл работал на лёгкой / средней / максимальной сложности.
        min_gap = DIFF_CONFIG.get(
            getattr(self, 'difficulty', 'easy'), DIFF_CONFIG['easy']
        )['min_gap']
        _filtered_notes = []
        _last_t = -1e9
        for _note in self.level_notes:
            _t = float(_note.get('t', 0.0))
            if _t - _last_t >= min_gap:
                _filtered_notes.append(_note)
                _last_t = _t
        self.level_notes = _filtered_notes
        # Apply audio offset compensation (0.05s for Kivy Android buffer)
        self._audio_offset = DEFAULT_AUDIO_OFFSET  # 0.05s underrun compensation
        # --- Р”РРќРђРњРР§Р•РЎРљРР™ BPM РёР· РјРµС‚Р°РґР°РЅРЅС‹С… РєР°СЂС‚С‹ ---------------------------
        self.bpm = float(self.map_data.get('bpm', 162.35))
        try:
            self._audio_load(song_path)
        except Exception as e:  # noqa: BLE001
            print('[SoundGrip] SoundLoader РЅРµ СЃРјРѕРі: %s' % e)
        if self._sound is None:
            print('[SoundGrip] С‚СЂРµРє РЅРµ Р·Р°РіСЂСѓР·РёР»СЃСЏ -- РёРіСЂР°РµРј РїРѕ С‚Р°Р№РјРµСЂСѓ '
                  '(Р±РµР· Р·РІСѓРєР°)')
        print('[SoundGrip] С‚СЂРµРє: %s | РЅРѕС‚: %d | %.0f СЃ'
              % (self.track_title, len(self._map_notes),
                 float(self.map_data.get('duration') or 0.0)))
        # --- РќРђР”РЃР–РќРђРЇ Р”Р›РРўР•Р›Р¬РќРћРЎРўР¬ РўР Р•РљРђ (С„РёРЅРёС€ РЅРµ В«РїР»С‹РІС‘С‚В» РЅР° Android) ---
        # РќР° Android SoundLoader.length С‡Р°СЃС‚Рѕ РІРѕР·РІСЂР°С‰Р°РµС‚ 0 / -1 / РѕР±СЂРµР·Р°РЅРЅРѕРµ
        # Р·РЅР°С‡РµРЅРёРµ, РїРѕСЌС‚РѕРјСѓ РґР»РёС‚РµР»СЊРЅРѕСЃС‚СЊ СЂР°СѓРЅРґР° СЃС‡РёС‚Р°РµРј РєР°Рє РјР°РєСЃРёРјСѓРј РёР· С‚СЂС‘С…
        # РёСЃС‚РѕС‡РЅРёРєРѕРІ: Р°РґРµРєРІР°С‚РЅРѕР№ РґР»РёРЅС‹ Р·РІСѓРєР°, РІСЂРµРјРµРЅРё РїРѕСЃР»РµРґРЅРµР№ РЅРѕС‚С‹ + Р·Р°РїР°СЃ
        # 2.0 СЃ Рё РґР»РёС‚РµР»СЊРЅРѕСЃС‚Рё РёР· JSON-РєР°СЂС‚С‹.
        map_dur = float(self.map_data.get('duration') or 0.0)
        sound_dur = float(self.real_duration) if self.real_duration and self.real_duration > 0 else 0.0
        real_dur = sound_dur if sound_dur > 0 else map_dur
        # Убрать ноты из последних 3.0 с трека, чтобы финиш прошёл без новых сфер
        if real_dur > 3.0:
            _note_cut_t = real_dur - 3.0
            self.level_notes = [
                n for n in self.level_notes if float(n.get('t', 0.0)) <= _note_cut_t
            ]
        max_note_t = 0.0
        if self._map_notes:
            try:
                max_note_t = max(float(n.get('t', 0.0)) for n in self._map_notes)
            except Exception:                       # noqa: BLE001
                max_note_t = 0.0
        # sound.length РЅР° Android РЅРµ РЅР°РґС‘Р¶РµРЅ: РґРѕРІРµСЂСЏРµРј С‚РѕР»СЊРєРѕ РµСЃР»Рё РЅРµ РєРѕСЂРѕС‡Рµ
        # РІСЂРµРјРµРЅРё РїРѕСЃР»РµРґРЅРµР№ РЅРѕС‚С‹ (РёРЅР°С‡Рµ С‚СЂРµРє СЏРІРЅРѕ РЅРµРґРѕР·Р°РіСЂСѓР¶РµРЅ / Р±РёС‚).
        audio_dur = sound_dur if (sound_dur > 0 and sound_dur >= max_note_t * 0.9) else 0.0
        # Длительность трека = реальная длина аудио (без искусственного удлинения
        # за конец звука); TRACK_DURATION_OVERRIDE применяется в main.py.
        if real_dur > 0:
            self.track_duration = real_dur
        else:
            self.track_duration = max_note_t + 2.0
        print('[SoundGrip] track_duration=%.1f (sound=%.1f, max_note=%.1f, map=%.1f)'
              % (self.track_duration, sound_dur, max_note_t, map_dur))
        self.hp = 100.0
        self.max_hp = 100.0
        self._update_hp_bar()

    def set_volume(self, v):
        """Р“СЂРѕРјРєРѕСЃС‚СЊ РјСѓР·С‹РєРё (0..1) -- РёР· РїСѓРЅРєС‚Р° РјРµРЅСЋ <Р—РІСѓРє> / РїР°РЅРµР»Рё РїР°СѓР·С‹."""
        self.volume = max(0.0, min(1.0, float(v)))
        if self._sound is not None:
            try:
                self._sound.volume = self.volume
            except Exception:                       # noqa: BLE001
                pass

    def _stop_sound(self):
        """РџРѕР»РЅР°СЏ РѕСЃС‚Р°РЅРѕРІРєР° РјСѓР·С‹РєРё. РћС€РёР±РєРё Р·РІСѓРєР° РЅРµ СЂРѕРЅСЏСЋС‚ РёРіСЂСѓ."""
        if self._sound is not None:
            try:
                self._sound.stop()
            except Exception:                   # noqa: BLE001
                pass

    def stop_playback(self):
        """РџРѕР»РЅС‹Р№ СЃР±СЂРѕСЃ Р·РІСѓРєР°, РїРѕР»СЏ Рё РЎРћРЎРўРћРЇРќРРЇ: РјРµРЅСЋ, РїСЂРµРІСЊСЋ, РІРѕР·РІСЂР°С‚.

        state РѕР±СЏР·Р°РЅ РІРµСЂРЅСѓС‚СЊСЃСЏ Рє 'ready': РёРЅР°С‡Рµ РїРѕСЃР»Рµ <Р­С„С„РµРєС‚РѕРІ> / РїР°СѓР·С‹ /
        С„РёРЅРёС€Р° РѕРЅ Р·Р°Р»РёРїР°РµС‚ (effects/ended/paused), start_track() РІС‹С…РѕРґРёС‚ СЂР°РЅРѕ
        -- РёРіСЂР° СЃС‚Р°СЂС‚СѓРµС‚ Р±РµР· Р·РІСѓРєР°, Р° РІ СЂРµР¶РёРјРµ effects СЃС„РµСЂС‹ СЂРµР¶СѓС‚СЃСЏ СЃР°РјРё.
        """
        self._stop_sound()
        self._paused_pos = 0.0
        self.pause_time = 0.0
        self._perf_start = None
        self._cur_now = None            # РїСѓС‚СЊ СЃС„РµСЂС‹ Р·Р°РЅРѕРІРѕ, Р±РµР· С…РІРѕСЃС‚Р° РєР°РґСЂР°
        self._last_mouse = None         # СЃР»РµРґ Р»РµР·РІРёСЏ РЅРµ С‚СЏРЅРµС‚СЃСЏ С‡РµСЂРµР· РїР°СѓР·Сѓ
        self._fx_clock = 0.0            # С‡Р°СЃС‹ РїСЂРµРІСЊСЋ СЌС„С„РµРєС‚РѕРІ СЃ РЅСѓР»СЏ
        for s in list(self._active):
            self._remove(s)
        self._active = []
        self.fx.set_stars([])
        self.hide_pause_menu()          # РѕРєРЅРѕ РїР°СѓР·С‹ -- РїСЂРѕС‡СЊ
        self.is_paused = False
        self.state = 'ready'

    # --- Р°СѓРґРёРѕ-С‡Р°СЃС‹ -----------------------------------------------------------
    def audio_now(self):
        """Р’СЂРµРјСЏ С‚СЂРµРєР°, СЃ: РіРёР±СЂРёРґРЅС‹Рµ С‡Р°СЃС‹.

        Р‘Р°Р·Р° -- СЃС‚РµРЅР° (perf_counter), СЃРёРЅС…СЂРѕРЅ РЅР° СЃС‚Р°СЂС‚Рµ/РїСЂРѕРґРѕР»Р¶РµРЅРёРё.
        Sound.get_pos() РїРѕРґ SDL2 РґР»СЏ WAV РјРѕР¶РµС‚ Р—РђРЎРўР РЇРўР¬ РЅР° РЅСѓР»Рµ (РїСЂРѕРІРµСЂРµРЅРѕ
        РїСЂРѕР±РЅРёРєРѕРј), РїРѕСЌС‚РѕРјСѓ РґРѕРІРµСЂСЏРµРј РµРјСѓ С‚РѕР»СЊРєРѕ РµСЃР»Рё РѕРЅ РёРґС‘С‚ (gp > 0) Рё РЅРµ
        СЂР°Р·РѕС€С‘Р»СЃСЏ СЃРѕ СЃС‚РµРЅРѕР№ РґР°Р»СЊС€Рµ 2 СЃ. РРЅР°С‡Рµ -- СЃС‚РµРЅР°.
        """
        if self.state == 'effects':
            return self._fx_clock       # РїСЂРµРІСЊСЋ РёРґС‘С‚ Р±РµР· РјСѓР·С‹РєРё: СЃРІРѕРё С‡Р°СЃС‹
        if self.state == 'playing' or self.state == 'ended':
            if self._perf_start is None:
                self._perf_start = time.perf_counter()
            wall = self._paused_pos + (time.perf_counter() - self._perf_start)
            if self._sound is not None:
                try:
                    gp = float(self._sound.get_pos())
                    if gp > 0.0 and abs(gp - wall) < 2.0:
                        return gp
                except Exception:                   # noqa: BLE001
                    pass
            # Р·РІСѓРє СЃР»С‹С€РµРЅ СЃ Р·Р°РґРµСЂР¶РєРѕР№ Р»Р°С‚РµРЅС‚РЅРѕСЃС‚Рё -> С‡Р°СЃС‹ РѕС‚СЃС‚Р°СЋС‚ СЂРѕРІРЅРѕ РЅР° РЅРµС‘,
            # РєРѕР»СЊС†Рѕ РґРѕР¶РёРјР°РµС‚СЃСЏ РІ РјРѕРјРµРЅС‚, РєРѕРіРґР° РєРёРє Р·РІСѓС‡РёС‚ РІ С‚СЂРµРєРµ
            return max(0.0, wall - self._audio_offset - self.audio_offset_sec)
        return self._paused_pos


    # --- СЃС‚Р°СЂС‚ / РїР°СѓР·Р° --------------------------------------------------------
    def start_track(self):
        # РћСЃС‚Р°РЅРѕРІРёС‚СЊ Р·Р°С†РёРєР»РµРЅРЅСѓСЋ РјСѓР·С‹РєСѓ РјРµРЅСЋ, РµСЃР»Рё РІРґСЂСѓРі РёРіСЂР°Р»Р°,
        # С‡С‚РѕР±С‹ РѕРЅР° РЅРµ РЅР°РєР»Р°РґС‹РІР°Р»Р°СЃСЊ РЅР° РёРіСЂРѕРІРѕР№ С‚СЂРµРє.
        try:
            app = App.get_running_app()
            if app._menu_sound is not None:
                app._menu_sound.stop()
        except Exception:                       # noqa: BLE001
            pass

        if self.state == 'paused':
            if self._audio_unpause():
                # Kivy-РІРµС‚РєР°: seek РІС‹РїРѕР»РЅРµРЅ РІ _audio_unpause,
                # Р¶С‘СЃС‚РєР°СЏ СЃРёРЅС…СЂРѕРЅРёР·Р°С†РёСЏ РІ update() РїРѕРґРїСЂР°РІРёС‚ РїРѕР·РёС†РёСЋ
                pass
            # РёРіСЂРѕРІРѕРµ РІСЂРµРјСЏ/С‚Р°Р№РјРµСЂ СЃРїР°РІРЅР° РќР• СЃР±СЂР°СЃС‹РІР°РµРј (_idx/_map_notes
            # РЅРµ С‚СЂРѕРіР°РµРј, СЃС‚РµРЅР° РїСЂРѕРґРѕР»Р¶Р°РµС‚ РѕС‚ _paused_pos)
            self._perf_start = time.perf_counter()
            self.start_timestamp = self._perf_start
            # РЎРёРЅС…СЂРѕРЅРёР·РёСЂСѓРµРј РёРіСЂРѕРІС‹Рµ С‡Р°СЃС‹ СЃ РїРѕР·РёС†РёРµР№ Р°СѓРґРёРѕ РЅР° РїР°СѓР·Рµ,
            # С‡С‚РѕР±С‹ РЅРѕС‚С‹ Рё РїСЂРѕРіСЂРµСЃСЃ-Р±Р°СЂ РЅРµ СЂР°СЃСЃРёРЅС…СЂРѕРЅРёР·РёСЂРѕРІР°Р»РёСЃСЊ СЃРѕ Р·РІСѓРєРѕРј.
            self.game_time = self._paused_audio_pos
            self.state = 'playing'
            return
        if self.state in ('effects', 'ended'):
            # СЃС‚СЂР°С…РѕРІРєР° РѕС‚ Р·Р°Р»РёРїС€РµРіРѕ СЃРѕСЃС‚РѕСЏРЅРёСЏ (РїСЂРµРІСЊСЋ СЌС„С„РµРєС‚РѕРІ / С„РёРЅРёС€):
            # Р±РµР· РЅРµС‘ СЃС‚Р°СЂС‚ РёР· РјРµРЅСЋ РјРѕР»С‡Р° РІС‹С…РѕРґРёС‚ -- РёРіСЂР° РёРґС‘С‚ Р±РµР· Р·РІСѓРєР°,
            # Р° РІ СЂРµР¶РёРјРµ effects СЃС„РµСЂС‹ СЂРµР¶СѓС‚СЃСЏ СЃР°РјРё (_effects_autoslice)
            self.reset()
        if self.state != 'ready':
            return
        # Р–РЃРЎРўРљРР™ СЃР±СЂРѕСЃ РЅРѕРІРѕР№ РїР°СЂС‚РёРё: СЃС‡С‘С‚/РєРѕРјР±Рѕ/Р±Р°СЂ РІСЃРµРіРґР° СЃ РЅСѓР»СЏ.
        # stop_playback (РІС‹С…РѕРґ РІ РјРµРЅСЋ РёР· РїР°СѓР·С‹) РїРѕР»Рµ С‡РёСЃС‚РёС‚, РЅРѕ РќР• РѕР±РЅСѓР»СЏРµС‚
        # РѕС‡РєРё -- РёРЅР°С‡Рµ РЅРѕРІР°СЏ РёРіСЂР° СЃС‚Р°СЂС‚РѕРІР°Р»Р° Р±С‹ СЃРѕ СЃС‚Р°СЂС‹Рј СЃС‡С‘С‚РѕРј/СЃРµСЂРёРµР№.
        # reset() РёРґРµРјРїРѕС‚РµРЅС‚РµРЅ, Р·РѕРІС‘Рј Рё РёР· effects/ended -- РґСѓР±Р»СЊ Р±РµР· РІСЂРµРґР°.
        self.reset()
        self._perf_start = time.perf_counter()
        self.start_timestamp = self._perf_start
        self._paused_pos = 0.0
        if self._sound is not None:
            try:
                self._sound.volume = float(getattr(self, 'volume', 0.8))
            except Exception:
                pass
        if self._sound is not None:
            try:
                self._sound.play()
            except Exception:                       # noqa: BLE001
                pass
        self.state = 'playing'

    def toggle_pause(self):
        if self.state == 'playing':
            # 1) РЅР°РјРµСЂС‚РІРѕ С„РёРєСЃРёСЂСѓРµРј С‚РѕС‡РЅРѕРµ РІСЂРµРјСЏ РР“Р РћР’РћР“Рћ С‚Р°Р№РјРµСЂР° --
            #    РёСЃС‚РѕС‡РЅРёРє РёСЃС‚РёРЅС‹ РґР»СЏ СЃРїР°РІРЅР°/С…РёС‚Р±РѕРєСЃРѕРІ
            self.pause_time = float(self.audio_now())
            self._paused_pos = self.pause_time
            # 2) Kivy Sound.stop() вЂ” РїРѕР·РёС†РёСЋ РІРѕСЃСЃС‚Р°РЅРѕРІРёРј РЅР° СЂРµР·СЋРјРµ (reload + seek)
            #    РґРІРёР¶РєР° (WAV/MP3/OGG, 100% РіР°СЂР°РЅС‚РёСЏ); Android/Kivy:
            #    stop+unload -- РїРѕР·РёС†РёСЏ РІРѕСЃСЃС‚Р°РЅРѕРІРёС‚СЃСЏ РЅР° СЂРµР·СЋРјРµ (reload+seek)
            self._audio_pause()
            self.state = 'paused'
            self._touches.clear()       # РјСѓР»СЊС‚РёС‚Р°С‡: СЃР±СЂРѕСЃРёС‚СЊ РІСЃРµ РїР°Р»СЊС†С‹ РЅР° РїР°СѓР·Сѓ
            self.is_paused = True
            self.show_pause_menu()
            self._update_gear_visibility()
        elif self.state == 'paused':
            self.is_paused = False
            self.hide_pause_menu()
            self._last_mouse = None    # СЃРІР°Р№Рї С‡РµСЂРµР· РїР°СѓР·Сѓ РЅРµ С‚СЏРµС‚ СЃР»РµРґ
            self._cur_now = None       # РїСѓС‚СЊ СЃС„РµСЂ -- СЃС‚СЂРѕРіРѕ СЃ pause_time
            self.start_track()          # СЂРµР·СЋРј: unpause (РџРљ) РёР»Рё reload+seek
            self._update_gear_visibility()

    def _seek_resume(self, sound):
        """РЎС‚Р°СЂС‚РѕРІР°СЏ РїРѕР·РёС†РёСЏ СЃРІРµР¶РµР·Р°РіСЂСѓР¶РµРЅРЅРѕРіРѕ Р·РІСѓРєР° (Р·РѕРІС‘С‚СЃСЏ СЃРѕ СЃР»РµРґСѓСЋС‰РµРіРѕ
        РєР°РґСЂР° РїРѕСЃР»Рµ play): РґРІРёРіР°РµРј РЅР° pause_time Рё РїРµС‡Р°С‚Р°РµРј РґРёР°РіРЅРѕСЃС‚РёРєСѓ."""
        if self.state != 'playing' or self.pause_time <= 0.0:
            return
        try:
            sound.seek(self.pause_time)
            gp = float(sound.get_pos())
            print('[PAUSE] СЂРµР·СЋРј: pause_time=%0.1f c | seek -> get_pos=%0.1f c'
                  % (self.pause_time, gp))
        except Exception as e:                      # noqa: BLE001
            print('[PAUSE] СЂРµР·СЋРј: seek РЅРµРґРѕСЃС‚СѓРїРµРЅ Сѓ РґСЂР°Р№РІРµСЂР° (%s)' % e)



    def show_pause_menu(self):
        """РџРѕРєР°Р·Р°С‚СЊ РѕРєРЅРѕ РїР°СѓР·С‹: РїРѕР»РЅРѕСЌРєСЂР°РЅРЅС‹Р№ СЃР»РѕР№ (Р·Р°С‚РµРјРЅРµРЅРёРµ 0.65) СЃ
        С†РµРЅС‚СЂР°Р»СЊРЅРѕР№ РЅРµРѕРЅРѕРІРѕР№ РїР°РЅРµР»СЊСЋ -- С†РµРЅС‚СЂРѕРІРєСѓ РґРµСЂР¶РёС‚ pos_hint РїР°РЅРµР»Рё,
        СЂСѓРєР°РјРё size/pos РЅРµ РґРІРёРіР°РµРј."""
        if getattr(self, 'state', '') in ('gameover', 'collapsing'):
            return
        self._close_all_menus()
        if self._pause_menu is None:
            self._pause_menu = PauseMenu(
                on_resume=self.toggle_pause,
                on_settings=self._pause_settings,
                on_main_menu=self._pause_to_main_menu,
                on_quit=self._pause_quit,
                on_volume_delta=self._pause_volume_delta,
                on_volume_get=lambda: self.volume,
                on_volume_set=self._pause_volume_set,
                on_vibration_get=self._pause_vibration_get,
                on_vibration_set=self._pause_vibration_set,
            )
        if self._pause_menu.parent is None:
            self.add_widget(self._pause_menu)

    def hide_pause_menu(self):
        """РЈР±СЂР°С‚СЊ РѕРєРЅРѕ РїР°СѓР·С‹ (РІРѕР·РѕР±РЅРѕРІР»РµРЅРёРµ / СѓС…РѕРґ РІ РіР»Р°РІРЅРѕРµ РјРµРЅСЋ)."""
        if self._pause_menu is not None and self._pause_menu.parent is not None:
            self.remove_widget(self._pause_menu)

    def _pause_settings(self):
        """РљРЅРѕРїРєР° В«РќР°СЃС‚СЂРѕР№РєРё Р·РІСѓРєР°В»: РѕС‚РєСЂС‹С‚СЊ СЃР»РѕР№ <Р—РІСѓРє> РїСЂСЏРјРѕ РїРѕРІРµСЂС… РїР°СѓР·С‹."""
        if self._pause_menu is not None:
            self._pause_menu.show_sound()

    def _pause_volume_set(self, v):
        """РђР±СЃРѕР»СЋС‚РЅР°СЏ РіСЂРѕРјРєРѕСЃС‚СЊ РёР· РїРѕР»Р·СѓРЅРєР° Р·РІСѓРєР° РїР°СѓР·С‹.

        Р§РµСЂРµР· App.set_volume(value) Р·РЅР°С‡РµРЅРёРµ РїРѕРїР°РґР°РµС‚ РІ game.set_volume
        (С‚РµРєСѓС‰РёР№ С‚СЂРµРє РјРµРЅСЏРµС‚СЃСЏ РјРіРЅРѕРІРµРЅРЅРѕ) Рё РІ self.volume, РєРѕС‚РѕСЂРѕРµ
        РїСЂРёРјРµРЅСЏРµС‚СЃСЏ Рє РЅРѕРІРѕРјСѓ Р·РІСѓРєСѓ РїСЂРё РІРѕР·РѕР±РЅРѕРІР»РµРЅРёРё (_audio_unpause).
        """
        v = max(0.0, min(1.0, float(v)))
        try:
            app = App.get_running_app()
        except Exception:  # noqa: BLE001
            app = None
        if app is not None:
            app.set_volume(v)
        else:
            self.set_volume(v)

    def _pause_vibration_get(self):
        try:
            return bool(getattr(App.get_running_app(), 'vibration_enabled', True))
        except Exception:  # noqa: BLE001
            return True

    def _pause_vibration_set(self, active):
        try:
            app = App.get_running_app()
        except Exception:  # noqa: BLE001
            return
        app.vibration_enabled = bool(active)

    def _pause_volume_delta(self, delta):
        """В±РіСЂРѕРјРєРѕСЃС‚СЊ РёР· РїР°РЅРµР»Рё РїР°СѓР·С‹; СЃРёРЅС…СЂРѕРЅ App, С‡С‚РѕР±С‹ РјРµРЅСЋ <Р—РІСѓРє>
        РїРѕСЃР»Рµ РІС‹С…РѕРґР° РёР· РёРіСЂС‹ РїРѕРєР°Р·Р°Р»Рѕ С‚РѕС‚ Р¶Рµ СѓСЂРѕРІРµРЅСЊ."""
        v = max(0.0, min(1.0, self.volume + float(delta)))
        try:
            from kivy.app import App as _App
            app = _App.get_running_app()
        except Exception:                       # noqa: BLE001
            app = None
        if app is not None:
            app.set_volume(v)                   # App СЃР°Рј Р·РѕРІС‘С‚ game.set_volume(v)
        else:
            self.set_volume(v)                  # headless/С‚РµСЃС‚С‹

    def _pause_to_main_menu(self):
        self.hide_pause_menu()
        self.is_paused = False
        if self.on_menu is not None:
            self.on_menu()

    def _pause_quit(self):
        from kivy.app import App as _App
        app = _App.get_running_app()
        if app is not None:
            app.stop()



