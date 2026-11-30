# -*- coding: utf-8 -*-
"""Обёртка над нативным android.media.MediaPlayer через jnius (только Android)."""

import os
import time

from kivy.utils import platform

# jnius для доступа к Android API (python-for-android). На десктопе jnius
# отсутствует — создание экземпляра класса вызовет RuntimeError.
try:
    from jnius import autoclass as _jnius_autoclass
except Exception:  # noqa: BLE001
    _jnius_autoclass = None


class _AndroidMediaPlayerSound:
    """РћР±С‘СЂС‚РєР° РЅР°Рґ android.media.MediaPlayer С‡РµСЂРµР· jnius (С‚РѕР»СЊРєРѕ Android).

    MediaPlayer РєРѕСЂСЂРµРєС‚РЅРѕ РїРѕРґРґРµСЂР¶РёРІР°РµС‚ pause()/start() Р±РµР· СЃР±СЂРѕСЃР° РїРѕР·РёС†РёРё,
    РІ РѕС‚Р»РёС‡РёРµ РѕС‚ SoundSDL2 (Kivy), РєРѕС‚РѕСЂС‹Р№ РїСЂРё stop()+play() СЃР±СЂР°СЃС‹РІР°РµС‚ MP3 РІ 0.0.
    """

    def __init__(self, path):
        if _jnius_autoclass is None:
            raise RuntimeError('jnius.autoclass РЅРµРґРѕСЃС‚СѓРїРµРЅ')
        MediaPlayer = _jnius_autoclass('android.media.MediaPlayer')
        self._mp = MediaPlayer()
        # РЇРІРЅРѕ Р·Р°РґР°С‘Рј РјРµРґРёР°РїРѕС‚РѕРє Android (STREAM_MUSIC = 3) РґРѕ setDataSource/prepare
        try:
            self._mp.setAudioStreamType(3)
        except Exception:  # noqa: BLE001
            pass
        self._duration = 0.0
        self._vol = 1.0
        self._loaded = False
        last_err = None
        afd = None
        # 1) РџС‹С‚Р°РµРјСЃСЏ РѕС‚РєСЂС‹С‚СЊ РєР°Рє РѕР±С‹С‡РЅС‹Р№ С„Р°Р№Р» (С„Р°Р№Р» РЅР° РґРёСЃРєРµ / м™ёл¶Ђ С…СЂР°РЅРёР»РёС‰Рµ)
        try:
            self._mp.setDataSource(os.path.abspath(path))
        except Exception as e:
            last_err = e
            # 2) РќР° Android СЂРµСЃСѓСЂСЃС‹ РІРЅСѓС‚СЂРё APK вЂ” С‡РµСЂРµР· AssetFileDescriptor
            try:
                AssetFileDescriptor = _jnius_autoclass('android.content.res.AssetFileDescriptor')
                PythonActivity = _jnius_autoclass('org.kivy.android.PythonActivity')
                activity = PythonActivity.mActivity
                afd = activity.getAssets().openFd(path)
                self._mp.setDataSource(afd.getFileDescriptor(), afd.getStartOffset(), afd.getLength())
            except Exception as e2:
                raise RuntimeError('Cannot set data source: %s / %s' % (last_err, e2))
        # РџСЂРёРЅСѓРґРёС‚РµР»СЊРЅР°СЏ РіСЂРѕРјРєРѕСЃС‚СЊ Рё prepare
        v = float(self._vol)
        self._mp.setVolume(v, v)
        self._mp.prepare()
        # Р—Р°РєСЂС‹РІР°РµРј afd С‚РѕР»СЊРєРѕ РџРћРЎР›Р• prepare (РµСЃР»Рё РѕС‚РєСЂС‹РІР°Р»Рё С‡РµСЂРµР· AssetFileDescriptor)
        if afd is not None:
            try:
                afd.close()
            except Exception:  # noqa: BLE001
                pass
        self._duration = float(self._mp.getDuration()) / 1000.0
        self._loaded = True

    @property
    def length(self):
        return self._duration

    @property
    def volume(self):
        return self._vol

    @volume.setter
    def volume(self, v):
        self._vol = max(0.0, min(1.0, float(v)))
        try:
            self._mp.setVolume(self._vol, self._vol)
        except Exception:  # noqa: BLE001
            pass

    def play(self):
        try:
            v = float(self._vol)
            self._mp.setVolume(v, v)
        except Exception:  # noqa: BLE001
            pass
        try:
            self._mp.start()
        except Exception:  # noqa: BLE001
            pass

    def pause(self):
        try:
            self._mp.pause()
        except Exception:  # noqa: BLE001
            pass

    def stop(self):
        try:
            if self._mp.isPlaying():
                self._mp.pause()
            self._mp.seekTo(0)
        except Exception:  # noqa: BLE001
            pass

    def unload(self):
        try:
            self._mp.stop()
        except Exception:  # noqa: BLE001
            pass
        try:
            self._mp.reset()
        except Exception:  # noqa: BLE001
            pass
        try:
            self._mp.release()
        except Exception:  # noqa: BLE001
            pass

    def seek(self, sec):
        try:
            self._mp.seekTo(int(float(sec) * 1000))
        except Exception:  # noqa: BLE001
            pass

    def get_pos(self):
        try:
            return float(self._mp.getCurrentPosition()) / 1000.0
        except Exception:  # noqa: BLE001
            return 0.0

    @property
    def state(self):
        try:
            return 'play' if self._mp.isPlaying() else 'stop'
        except Exception:  # noqa: BLE001
            return 'stop'
