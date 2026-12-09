"""Raw, unnormalized mass clouds for unit-aware partial pairing.

Unlike :class:`masscrossing.cloud.Cloud`, the masses here are expressed in the
same original unit on both sides and are never rescaled: a source mass is the
maximum amount that source can send and a target mass is the maximum amount
that target can receive.  Individual zero-mass points are allowed as long as
the whole side carries positive total mass.
"""
from dataclasses import dataclass
from math import isfinite

from .coordinates import coordinates


def raw_masses(values, count=None, name='masses'):
    result = tuple(map(float, values))
    if not result or any(not isfinite(w) or w < 0 for w in result):
        raise ValueError(f'{name} must be finite, nonnegative and nonempty')
    if count is not None and len(result) != count:
        raise ValueError(f'{name} length must match point count')
    if max(result) == 0:
        raise ValueError(f'{name} must have positive total mass')
    return result


def rate_vector(values, count, name):
    """Coerce a scalar or a per-point sequence of unit-mass rates."""
    if isinstance(values, (int, float)) and not isinstance(values, bool):
        rate = float(values)
        if not isfinite(rate) or rate < 0:
            raise ValueError(f'{name} must be finite and nonnegative')
        return (rate,) * count
    rates = tuple(map(float, values))
    if len(rates) != count:
        raise ValueError(f'{name} length must match point count')
    if any(not isfinite(rate) or rate < 0 for rate in rates):
        raise ValueError(f'{name} must be finite and nonnegative')
    return rates


@dataclass(frozen=True, init=False)
class RawCloud:
    """Discrete points with raw supply/demand masses in one shared unit.

    The mass field is named ``masses``; ``weights`` is accepted as a keyword
    alias and exposed as a property so the cloud also interoperates with the
    normalized-mode attribute helpers.  Masses are never rescaled.
    """

    points: tuple[tuple[float, ...], ...]
    masses: tuple[float, ...]

    def __init__(self, points, masses=None, *, weights=None):
        if masses is None and weights is None:
            raise TypeError('RawCloud requires raw masses')
        if masses is not None and weights is not None:
            raise TypeError('pass either masses or weights, not both')
        mass_values = masses if masses is not None else weights
        points = coordinates(points)
        mass_values = raw_masses(mass_values, len(points), 'raw masses')
        object.__setattr__(self, 'points', points)
        object.__setattr__(self, 'masses', mass_values)

    @property
    def weights(self):
        """Alias of :attr:`masses` for compatibility with Cloud-style helpers."""
        return self.masses


def as_raw_cloud(value):
    """Coerce a :class:`RawCloud`, a ``(points, masses)`` pair or a
    Cloud-like object exposing ``points`` and ``masses``/``weights``."""
    if isinstance(value, RawCloud):
        return value
    if isinstance(value, tuple) and len(value) == 2:
        points, masses = value
        return RawCloud(points, masses)
    points = getattr(value, 'points', None)
    masses = getattr(value, 'masses', None)
    if masses is None:
        masses = getattr(value, 'weights', None)
    if points is not None and masses is not None:
        return RawCloud(points, masses)
    raise TypeError('expected RawCloud or (points, masses)')
