'''Neutral, descriptive comparison helpers for TNMAA.

This module deliberately avoids rankings, aggregate scores, and quality labels.
It compares measured values only; it does not infer artistic merit or intent.
'''
from __future__ import annotations

import math
from typing import Any, Dict, Iterable, List, Mapping, Optional


def build_relative_comparison(
    tracks: Iterable[Mapping[str, Any]],
    metric_units: Mapping[str, str],
    reference_id: Optional[str] = None,
) -> Dict[str, Any]:
    '''Build a descriptive comparison while preserving the supplied track order.

    Each track must contain a non-empty id, a title and a metrics mapping.
    Missing, non-numeric, NaN and infinite metric values are reported as None.
    Differences are calculated only against an explicitly selected reference.
    No normalization, ranking, or overall score is produced.
    '''
    track_list = list(tracks)
    if not track_list:
        raise ValueError('At least one track is required.')

    ids = []
    normalized_tracks = []
    for track in track_list:
        track_id = track.get('id')
        title = track.get('title')
        metrics = track.get('metrics')
        if not isinstance(track_id, str) or not track_id.strip():
            raise ValueError('Every track must have a non-empty string id.')
        if track_id in ids:
            raise ValueError(f'Duplicate track id: {track_id}')
        if not isinstance(title, str) or not title.strip():
            raise ValueError(f'Track {track_id} must have a non-empty title.')
        if not isinstance(metrics, Mapping):
            raise ValueError(f'Track {track_id} must provide a metrics mapping.')
        ids.append(track_id)
        normalized_tracks.append({'id': track_id, 'title': title, 'metrics': metrics})

    if reference_id is not None and reference_id not in ids:
        raise ValueError('The selected reference_id is not present in tracks.')

    comparisons: List[Dict[str, Any]] = []
    for metric_key, unit in metric_units.items():
        if not isinstance(metric_key, str) or not metric_key.strip():
            raise ValueError('Metric keys must be non-empty strings.')
        if not isinstance(unit, str) or not unit.strip():
            raise ValueError(f'Metric {metric_key} must have a display unit.')

        reference_value = None
        if reference_id is not None:
            reference_track = next(t for t in normalized_tracks if t['id'] == reference_id)
            reference_value = _finite_number(reference_track['metrics'].get(metric_key))

        values = []
        for track in normalized_tracks:
            value = _finite_number(track['metrics'].get(metric_key))
            delta = None
            if reference_id is not None and value is not None and reference_value is not None:
                delta = value - reference_value
                if delta == 0:
                    delta = 0.0
            values.append({
                'track_id': track['id'],
                'title': track['title'],
                'value': value,
                'delta_from_reference': delta,
                'status': 'measured' if value is not None else 'not_measured',
            })

        comparisons.append({
            'metric': metric_key,
            'unit': unit,
            'reference_track_id': reference_id,
            'reference_value': reference_value,
            'values': values,
            'interpretation': 'descriptive_only',
        })

    return {
        'comparison_type': 'relative_descriptive',
        'reference_track_id': reference_id,
        'tracks': [{'id': t['id'], 'title': t['title']} for t in normalized_tracks],
        'metrics': comparisons,
        'ranking': None,
        'overall_quality_score': None,
        'notice': 'EBU is a technical reference, not an aesthetic standard.',
    }


def _finite_number(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None
