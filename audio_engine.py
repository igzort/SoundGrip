# -*- coding: utf-8 -*-
"""Аудио-движок для ПК на базе pygame.mixer с LRU-кэшем на 4 трека.

Заменяет тормозной Kivy SoundLoader (ffpyplayer) на ПК. Предоставляет
PygameSoundAdapter, повторяющий интерфейс Kivy Sound
(volume / length / state / loop / play / stop / pause / unpause / seek /
get_pos / unload), чтобы остальной код игры менялся минимально.

Длинная музыка (use_music=True, по умолчанию в load_pc_sound) играет через
pygame.mixer.music: SDL2_mixer стримит трек, ресемплит 22050/44100 Hz без
слоу-мо, поддерживает мгновенный старт/паузу и seek через start=. Длительность
берётся один раз в LRU-кэш _LEN_CACHE (pygame.mixer.Sound.get_length).
Короткие SFX (play_sfx_pc) остаются на pygame.mixer.Sound / отдельных каналах.
"""

import os
import time
from collections import OrderedDict

import pygame

MAX_CACHE = 4
_MAX_LEN_CACHE = 64
_SOUND_CACHE: "OrderedDict[str, pygame.mixer.Sound]" = OrderedDict()
_SFX_CACHE: dict = {}
_LEN_CACHE: "OrderedDict[str, float]" = OrderedDict()

_mixer_initialized = False
_ACTIVE_MUSIC_PATH = None


def ensure_mixer():
    """Инициализировать pygame.mixer один раз: 16-bit, стерео, буфер 2048, 8 каналов.
    Большой буфер устраняет опустошение буфера (underrun) и щелчки/фризы на Windows
    при рендере Kivy. Частота берется SDL2_mixer автоматически (ресемплинг треков
    с любой частотой без слоу-мо)."""
    global _mixer_initialized
    if _mixer_initialized:
        return True
    if pygame.mixer.get_init() is None:
        pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=2048)
        pygame.mixer.set_num_channels(8)
        print('[AudioEngine] mixer ready:', pygame.mixer.get_init())
    _mixer_initialized = True
    return _mixer_initialized


def _get_length(abs_path):
    """Длительность трека в секундах.

    Декодирование через pygame.mixer.Sound убрано: оно фризит поток при запуске
    трека и возвращает неверную удвоенную длину для MP3 22050 Hz. Точная
    длительность берётся game_audio_pause.py из map_data['duration'], поэтому
    функция возвращает 0.0.
    """
    return 0.0


def load_pc_sound(path, channel_idx=0, use_music=True):
    """Загрузить трек и вернуть PygameSoundAdapter.

    use_music=True — воспроизведение через pygame.mixer.music (стриминг
    SDL2_mixer: нет полного декодирования в PCM, ресемплинг без слоу-мо,
    мгновенный seek через start=). Длительность берётся из _LEN_CACHE.
    use_music=False — короткие SFX через pygame.mixer.Sound на канале channel_idx.
    """
    ensure_mixer()
    abs_path = os.path.abspath(path)
    if not os.path.isfile(abs_path):
        print('[AudioEngine] NOT FOUND:', abs_path)
        return None
    cached = _SOUND_CACHE.get(abs_path)
    if cached is not None:
        _SOUND_CACHE.move_to_end(abs_path)
        return PygameSoundAdapter(cached, channel_idx=channel_idx,
                                  use_music=use_music, abs_path=abs_path)
    if use_music:
        # Музыка стримится через mixer.music — не держим декодированный PCM в _SOUND_CACHE.
        return PygameSoundAdapter(None, channel_idx=channel_idx,
                                  use_music=True, abs_path=abs_path)
    sound = pygame.mixer.Sound(abs_path)
    _SOUND_CACHE[abs_path] = sound
    if len(_SOUND_CACHE) > MAX_CACHE:
        _SOUND_CACHE.popitem(last=False)
    print('[AudioEngine] loaded:', os.path.basename(abs_path))
    return PygameSoundAdapter(sound, channel_idx=channel_idx,
                              use_music=False, abs_path=abs_path)


class PygameSoundAdapter:
    """Адаптер под интерфейс Kivy Sound.

    use_music=True — управление через глобальный pygame.mixer.music
    (SDL2_mixer стрим; один трек сразу); иначе — через pygame.mixer.Channel
    + pygame.mixer.Sound.
    """

    def __init__(self, sound, channel_idx=0, use_music=False, abs_path=None):
        ensure_mixer()
        self._sound = sound
        self._path = abs_path
        self._channel_idx = channel_idx
        self._use_music = bool(use_music)
        self._channel = None if self._use_music else pygame.mixer.Channel(channel_idx)
        self._volume = 1.0
        self._state = 'stop'
        self._play_t0 = 0.0
        self._base_pos = 0.0
        self._paused = False
        self.loop = False
        self.volume = 1.0  # применить громкость через setter

    @property
    def volume(self):
        return self._volume

    @volume.setter
    def volume(self, value):
        self._volume = max(0.0, min(1.0, float(value)))
        if self._use_music:
            try:
                pygame.mixer.music.set_volume(self._volume)
            except Exception:  # noqa: BLE001
                pass
            return
        if self._channel is not None:
            try:
                self._channel.set_volume(self._volume)
            except Exception:  # noqa: BLE001
                pass
        try:
            self._sound.set_volume(self._volume)
        except Exception:  # noqa: BLE001
            pass

    @property
    def length(self):
        if self._use_music and self._path:
            try:
                return float(_get_length(self._path))
            except Exception:  # noqa: BLE001
                return 0.0
        try:
            return float(self._sound.get_length())
        except Exception:  # noqa: BLE001
            return 0.0

    @property
    def state(self):
        return self._state

    @state.setter
    def state(self, value):
        self._state = value

    def play(self):
        ensure_mixer()
        if self._use_music:
            global _ACTIVE_MUSIC_PATH
            _ACTIVE_MUSIC_PATH = self._path
            try:
                pygame.mixer.music.stop()
                if self._path:
                    pygame.mixer.music.load(self._path)
                pygame.mixer.music.set_volume(self._volume)
                pygame.mixer.music.play(loops=-1 if self.loop else 0, start=0.0)
            except Exception:  # noqa: BLE001
                return
            self._play_t0 = time.perf_counter()
            self._base_pos = 0.0
            self._paused = False
            self._state = 'play'
            return
        self._channel.stop()
        try:
            self._channel.play(self._sound, loops=-1 if self.loop else 0)
        except Exception:  # noqa: BLE001
            return
        try:
            self._channel.set_volume(self._volume)
        except Exception:  # noqa: BLE001
            pass
        self._play_t0 = time.perf_counter()
        self._base_pos = 0.0
        self._paused = False
        self._state = 'play'

    def stop(self):
        if self._use_music:
            global _ACTIVE_MUSIC_PATH
            if _ACTIVE_MUSIC_PATH != self._path:
                self._state = 'stop'
                self._paused = False
                return
            try:
                pygame.mixer.music.stop()
            except Exception:  # noqa: BLE001
                pass
            _ACTIVE_MUSIC_PATH = None
            self._state = 'stop'
            self._paused = False
            return
        try:
            self._channel.stop()
        except Exception:  # noqa: BLE001
            pass
        self._state = 'stop'
        self._paused = False

    def pause(self):
        if self._use_music:
            try:
                pygame.mixer.music.pause()
            except Exception:  # noqa: BLE001
                pass
            self._base_pos = self.get_pos()
            self._paused = True
            self._state = 'stop'
            return
        try:
            self._channel.pause()
        except Exception:  # noqa: BLE001
            pass
        self._base_pos = self.get_pos()
        self._paused = True
        self._state = 'stop'

    def unpause(self):
        if self._use_music:
            try:
                pygame.mixer.music.unpause()
            except Exception:  # noqa: BLE001
                pass
            self._play_t0 = time.perf_counter()
            self._paused = False
            self._state = 'play'
            return
        try:
            self._channel.unpause()
        except Exception:  # noqa: BLE001
            pass
        self._play_t0 = time.perf_counter()
        self._paused = False
        self._state = 'play'

    def seek(self, pos):
        pos = max(0.0, float(pos))
        if self._use_music:
            if abs(self.get_pos() - pos) < 0.35:
                return
            self._base_pos = pos
            self._play_t0 = time.perf_counter()
            try:
                pygame.mixer.music.play(loops=-1 if self.loop else 0, start=self._base_pos)
                pygame.mixer.music.set_volume(self._volume)
            except Exception:  # noqa: BLE001
                pass
            return
        self._base_pos = pos
        self._play_t0 = time.perf_counter()
        try:
            raw = self._sound.get_raw()
            # Реальная частота и каналы микшера, чтобы не было слоу-мо на треках с другой дискретизацией
            freq, _fmt, chans = pygame.mixer.get_init()
            freq = freq or 44100
            chans = chans or 2
            offset = int(self._base_pos * freq) * chans * 2
            if offset < len(raw):
                buf = bytes(raw[offset:])
                new_sound = pygame.mixer.Sound(buffer=buf)
                self._channel.stop()
                self._channel.play(new_sound, loops=-1 if self.loop else 0)
                self._channel.set_volume(self._volume)
                self._sound = new_sound
                self._state = 'play'
        except Exception:  # noqa: BLE001
            pass

    def get_pos(self):
        if self._paused:
            return self._base_pos
        try:
            return self._base_pos + (time.perf_counter() - self._play_t0)
        except Exception:  # noqa: BLE001
            return self._base_pos

    def unload(self):
        """Безопасный no-op: буфер остаётся в LRU-кэше для мгновенного перезапуска."""
        pass


def play_sfx_pc(path, volume=0.8):
    """Мгновенно сыграть короткий SFX на свободном канале 2..7 (не сбивает
    музыку меню на канале 0 и трек игры на канале 1)."""
    ensure_mixer()
    abs_path = os.path.abspath(path)
    sound = _SFX_CACHE.get(abs_path)
    if sound is None:
        sound = pygame.mixer.Sound(abs_path)
        _SFX_CACHE[abs_path] = sound
    vol = max(0.0, min(1.0, float(volume)))
    for ch in range(2, 8):
        channel = pygame.mixer.Channel(ch)
        try:
            if not channel.get_busy():
                channel.set_volume(vol)
                channel.play(sound)
                return
        except Exception:  # noqa: BLE001
            continue
    # Все каналы SFX заняты — перезаписываем последний.
    try:
        channel = pygame.mixer.Channel(7)
        channel.set_volume(vol)
        channel.play(sound)
    except Exception:  # noqa: BLE001
        pass