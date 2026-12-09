"""Routing network describing sources, unidirectional channels and targets."""
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Source:
    """A batch handed in at ``station`` carrying ``weight`` under ``label``."""
    station: str
    label: str
    weight: float


@dataclass(frozen=True, slots=True)
class Channel:
    """A one-way processing link between two stations.

    ``capacity`` is shared by every label: the sum of the entering weights of
    all labels on the channel cannot exceed it.  ``fee`` is the unit processing
    cost charged on the entering weight.  ``retention`` is the share of every
    entering label's weight that stays at the channel instead of moving on; the
    remaining ``1 - retention`` reaches the next station.  When ``relabel`` is
    given it maps each incoming label to the label used at the next station.
    """
    name: str
    source_station: str
    target_station: str
    capacity: float
    fee: float
    retention: float = 0.0
    relabel: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True, slots=True)
class Target:
    """A reception point demanding an exact weight under an allowed label set."""
    station: str
    required_weight: float
    allowed_labels: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class DeliveryNetwork:
    sources: tuple[Source, ...]
    channels: tuple[Channel, ...]
    targets: tuple[Target, ...]

    def __post_init__(self):
        sources = tuple(self.sources)
        channels = tuple(self.channels)
        targets = tuple(self.targets)
        if not sources:
            raise ValueError('at least one source batch is required')
        if not targets:
            raise ValueError('at least one reception target is required')
        stations = {source.station for source in sources}
        stations.update(target.station for target in targets)
        for channel in channels:
            stations.add(channel.source_station)
            stations.add(channel.target_station)
        names = [channel.name for channel in channels]
        if len(names) != len(set(names)):
            raise ValueError('channel names must be unique')
        for source in sources:
            if not _finite_positive(source.weight):
                raise ValueError(f'source weight at {source.station}/{source.label} must be positive')
        for target in targets:
            if not _finite_positive(target.required_weight):
                raise ValueError(f'target {target.station} must require a positive weight')
            if not target.allowed_labels:
                raise ValueError(f'target {target.station} must allow at least one label')
        for channel in channels:
            if not _finite_positive(channel.capacity):
                raise ValueError(f'channel {channel.name} capacity must be positive')
            if channel.fee < 0.0:
                raise ValueError(f'channel {channel.name} fee cannot be negative')
            if not 0.0 <= channel.retention < 1.0:
                raise ValueError(f'channel {channel.name} retention must lie in [0, 1)')
            outputs = [label for label, _ in channel.relabel]
            if len(outputs) != len(set(outputs)):
                raise ValueError(f'channel {channel.name} relabel map repeats an incoming label')
        object.__setattr__(self, 'sources', sources)
        object.__setattr__(self, 'channels', channels)
        object.__setattr__(self, 'targets', targets)


def _finite_positive(value):
    return value == value and value != float('inf') and value > 0.0
