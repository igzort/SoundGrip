# -*- coding: utf-8 -*-
"""progress_store — хранение выбранной сложности и статистики прохождения треков
в settings.json (пользовательская папка данных)."""

import json
import os

from kivy.core.window import Window
from kivy.utils import platform

DIFF_ORDER = ('easy', 'medium', 'hard')

DIFF_CONFIG = {
    'easy':   {'label': 'Лёгкая',       'min_gap': 0.28},
    'medium': {'label': 'Средняя',      'min_gap': 0.20},
    'hard':   {'label': 'Сложная', 'min_gap': 0.12},
}

SETTINGS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'settings.json')


def _clamp(value, low=0, high=100):
    """Ограничить значение диапазоном [low, high] и вернуть int."""
    return max(low, min(high, int(value)))


class ProgressStore(object):
    """Безопасное чтение/запись настроек и прогресса в settings.json."""

    def __init__(self, user_data_dir=None):
        self.path = SETTINGS_FILE

    def _read_raw(self):
        """Прочитать существующий settings.json, не падая на отсутствии/битом JSON."""
        try:
            with open(self.path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except (OSError, ValueError):
            return {}
        if not isinstance(data, dict):
            return {}
        return data

    def _write_raw(self, data):
        """Записать словарь в settings.json атомарно (UTF-8, без потери данных при сбое)."""
        directory = os.path.dirname(self.path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        tmp_path = self.path + '.tmp'
        with open(tmp_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, self.path)

    def get_difficulty(self):
        """Вернуть выбранную сложность ('easy' по умолчанию)."""
        data = self._read_raw()
        diff = data.get('difficulty', 'easy')
        if diff not in DIFF_ORDER:
            return 'easy'
        return diff

    def set_difficulty(self, diff):
        """Сохранить сложность, если она в DIFF_ORDER (остальные поля не затираются)."""
        if diff not in DIFF_ORDER:
            return
        data = self._read_raw()
        data['difficulty'] = diff
        self._write_raw(data)

    def get_display_mode(self) -> str:
        """Вернуть режим экрана ('fullscreen' по умолчанию)."""
        data = self._read_raw()
        return data.get('display_mode', 'fullscreen')

    def set_display_mode(self, mode: str):
        """Сохранить режим экрана в settings.json (остальные поля не затираются)."""
        data = self._read_raw()
        data['display_mode'] = str(mode)
        self._write_raw(data)

    def _track_entry(self, data, track_key):
        """Вернуть (и при 필요 создать) запись прогресса для трека."""
        tracks = data.setdefault('tracks', {})
        entry = tracks.get(track_key)
        if entry is None:
            entry = {
                'unlocked': {d: (d == 'easy') for d in DIFF_ORDER},
                'stats': {
                    d: {'attempts': 0, 'best_progress': 0, 'best_quality': 0, 'best_score': 0}
                    for d in DIFF_ORDER
                },
            }
            tracks[track_key] = entry
        return entry

    def get_track_stats(self, track_key, diff=None):
        """Вернуть статистику для трека (ключ = track.map_name.lower()) и сложности."""
        track_key = str(track_key).strip().lower().replace('-', '_')
        if diff is None:
            diff = self.get_difficulty()
        if diff not in DIFF_ORDER:
            diff = 'easy'

        data = self._read_raw()
        entry = self._track_entry(data, track_key)

        if diff == 'easy':
            unlocked = True
        else:
            unlocked = bool(entry.get('unlocked', {}).get(diff, False))

        stats = entry.get('stats', {}).get(diff, {})
        return {
            'unlocked': unlocked,
            'attempts': int(stats.get('attempts', 0)),
            'best_progress': int(stats.get('best_progress', 0)),
            'best_quality': int(stats.get('best_quality', 0)),
            'best_score': int(stats.get('best_score', 0)),
        }

    def record_attempt(self, track_key, diff, progress_pct, quality_pct, score, completed):
        """Записать попытку прохождения трека и обновить лучшие показатели."""
        track_key = str(track_key).strip().lower().replace('-', '_')
        if diff not in DIFF_ORDER:
            return

        data = self._read_raw()
        entry = self._track_entry(data, track_key)

        progress = _clamp(progress_pct)
        quality = _clamp(quality_pct)
        score_i = int(score)

        stats = entry.setdefault('stats', {}).setdefault(
            diff, {'attempts': 0, 'best_progress': 0, 'best_quality': 0, 'best_score': 0}
        )
        stats['attempts'] = int(stats.get('attempts', 0)) + 1
        stats['best_progress'] = max(int(stats.get('best_progress', 0)), progress)
        stats['best_quality'] = max(int(stats.get('best_quality', 0)), quality)
        stats['best_score'] = max(int(stats.get('best_score', 0)), score_i)

        if completed or stats['best_progress'] >= 100:
            unlocked = entry.setdefault('unlocked', {d: (d == 'easy') for d in DIFF_ORDER})
            if diff == 'easy':
                unlocked['medium'] = True
            elif diff == 'medium':
                unlocked['hard'] = True

        self._write_raw(data)


def apply_display_mode(mode: str):
    """Применить режим экрана: 'fullscreen' — развернуть окно, 'WxH' — фиксированный размер."""
    if platform == 'android':
        return
    if mode == 'fullscreen':
        Window.fullscreen = 'auto'
    else:
        try:
            w_str, h_str = str(mode).split('x', 1)
            Window.fullscreen = False
            Window.size = (int(w_str), int(h_str))
        except (ValueError, TypeError):
            Window.fullscreen = 'auto'