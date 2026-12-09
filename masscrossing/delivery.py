"""Result objects returned by the minimum-fee dispatcher."""
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class LabelFlow:
    """Weight moved under one label, split into the forwarded and retained parts."""
    label: str
    entering_weight: float
    forwarded_weight: float
    retained_weight: float
    outgoing_label: str


@dataclass(frozen=True, slots=True)
class ChannelUsage:
    """Per-channel occupancy, fee and the label-level flows entering the channel."""
    channel: str
    used_capacity: float
    capacity: float
    fee: float
    processing_fee: float
    retained_weight: float
    flows: tuple[LabelFlow, ...]


@dataclass(frozen=True, slots=True)
class TargetDelivery:
    """Weights arriving at one target, broken down by the arrival label."""
    target: str
    required_weight: float
    delivered_weight: float
    by_label: tuple[tuple[str, float], ...]


@dataclass(frozen=True, slots=True)
class SourceDispatch:
    """How one source batch's weight leaves its hand-in station."""
    station: str
    label: str
    weight: float
    to_channels: tuple[tuple[str, float], ...]
    to_targets: tuple[tuple[str, float], ...]


@dataclass(frozen=True, slots=True)
class DeliveryPlan:
    """A feasible minimum-fee plan with channel and target breakdowns."""
    total_fee: float
    total_supply: float
    total_delivered: float
    total_retained: float
    channel_usage: tuple[ChannelUsage, ...]
    target_deliveries: tuple[TargetDelivery, ...]
    source_dispatches: tuple[SourceDispatch, ...] = field(default_factory=tuple)

    def usage(self, channel_name):
        """Look up the occupancy record of one channel by name."""
        for usage in self.channel_usage:
            if usage.channel == channel_name:
                return usage
        raise KeyError(f'channel {channel_name} is not part of the plan')

    def delivery(self, target_station):
        """Look up the label-split delivery record of one reception target."""
        for record in self.target_deliveries:
            if record.target == target_station:
                return record
        raise KeyError(f'target {target_station} is not part of the plan')
