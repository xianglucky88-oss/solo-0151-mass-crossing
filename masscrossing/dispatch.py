"""Minimum-fee dispatch over unidirectional channels with label rules."""
from math import fsum, isclose

from .builder import compile_program
from .delivery import (ChannelUsage, DeliveryPlan, LabelFlow,
                       SourceDispatch, TargetDelivery)
from .labels import required_relabels, station_labels
from .network import DeliveryNetwork
from .simplex import LinearProgramInfeasible, linprog_min

BALANCE_TOLERANCE = 1e-8


class DeliveryInfeasible(ValueError):
    """Raised when no plan can satisfy every source, channel and target rule."""


def dispatch(network):
    """Return the minimum-fee :class:`DeliveryPlan` for ``network``.

    Raises :class:`DeliveryInfeasible` when the targets cannot simultaneously
    receive their exact required weights under the allowed labels while every
    source weight is fully sent and every channel capacity is respected.
    """
    if not isinstance(network, DeliveryNetwork):
        raise ValueError('dispatch expects a DeliveryNetwork instance')
    labels_by_station = station_labels(network)
    required_relabels(network, labels_by_station)
    _reject_unreachable_targets(network, labels_by_station)

    program = compile_program(network, labels_by_station)
    try:
        values = linprog_min(program.costs, program.eq_rows, program.eq_rhs,
                             program.ub_rows, program.ub_rhs)
    except LinearProgramInfeasible as exc:
        raise DeliveryInfeasible(
            '无法交付：来源权重、通道容量与目标接收条件无法同时满足') from exc

    return _build_plan(network, program, values)


def _reject_unreachable_targets(network, labels_by_station):
    for target in network.targets:
        reachable = set(labels_by_station.get(target.station, ()))
        if not reachable.intersection(target.allowed_labels):
            raise DeliveryInfeasible(
                f'无法交付：目标 {target.station} 允许的标签均无法到达')


def _build_plan(network, program, values):
    columns = program.columns
    channel_entries = {}
    target_entries = {}
    for value, column in zip(values, columns):
        if abs(value) < BALANCE_TOLERANCE:
            value = 0.0
        if column.kind == 'channel':
            channel_entries.setdefault(column.name, []).append((column, value))
        else:
            target_entries.setdefault(column.name, []).append((column, value))

    channel_usage = []
    total_retained = 0.0
    for channel in network.channels:
        entries = channel_entries.get(channel.name, [])
        flows = []
        used = fsum(weight for _, weight in entries)
        retained_total = 0.0
        for column, weight in entries:
            forwarded = weight * (1.0 - channel.retention)
            retained = weight * channel.retention
            retained_total += retained
            if weight <= 0.0:
                continue
            flows.append(LabelFlow(column.incoming, _round(weight),
                                   _round(forwarded), _round(retained),
                                   column.arrival))
        total_retained += retained_total
        channel_usage.append(ChannelUsage(
            channel.name, _round(used), channel.capacity, channel.fee,
            _round(used * channel.fee), _round(retained_total),
            tuple(sorted(flows, key=lambda flow: flow.label))))

    target_deliveries = []
    total_delivered = 0.0
    for target in network.targets:
        entries = target_entries.get(target.station, [])
        by_label = tuple(sorted(((column.incoming, _round(weight))
                                 for column, weight in entries if weight > 0.0),
                                key=lambda item: item[0]))
        delivered = fsum(weight for _, weight in entries)
        total_delivered += delivered
        if abs(delivered - target.required_weight) > BALANCE_TOLERANCE:
            raise DeliveryInfeasible(
                f'无法交付：目标 {target.station} 缺少 {target.required_weight - delivered} 权重')
        target_deliveries.append(TargetDelivery(
            target.station, target.required_weight, _round(delivered), by_label))

    source_dispatches = _source_dispatches(network, channel_entries, target_entries)
    total_supply = fsum(source.weight for source in network.sources)
    total_fee = fsum(usage.processing_fee for usage in channel_usage)

    plan = DeliveryPlan(
        _round(total_fee), _round(total_supply), _round(total_delivered),
        _round(total_retained), tuple(channel_usage),
        tuple(target_deliveries), tuple(source_dispatches))
    _verify_conservation(plan, network)
    return plan


def _source_dispatches(network, channel_entries, target_entries):
    dispatches = []
    for source in network.sources:
        to_channels = {}
        to_targets = {}
        for channel_name, entries in channel_entries.items():
            for column, weight in entries:
                if column.origin == source.station and column.incoming == source.label:
                    to_channels[channel_name] = to_channels.get(channel_name, 0.0) + weight
        for target_name, entries in target_entries.items():
            for column, weight in entries:
                if column.origin == source.station and column.incoming == source.label:
                    to_targets[target_name] = to_targets.get(target_name, 0.0) + weight
        dispatches.append(SourceDispatch(
            source.station, source.label, source.weight,
            tuple(sorted((name, _round(weight)) for name, weight in to_channels.items() if weight > 0.0)),
            tuple(sorted((name, _round(weight)) for name, weight in to_targets.items() if weight > 0.0))))
    return tuple(dispatches)


def _verify_conservation(plan, network):
    for usage in plan.channel_usage:
        if usage.used_capacity > usage.capacity + BALANCE_TOLERANCE:
            raise DeliveryInfeasible(f'通道 {usage.channel} 超出容量')
    if not isclose(plan.total_supply,
                   plan.total_delivered + plan.total_retained,
                   abs_tol=BALANCE_TOLERANCE):
        raise DeliveryInfeasible('来源权重未能全部发出或到达目标')
    for delivery in plan.target_deliveries:
        if not isclose(delivery.delivered_weight, delivery.required_weight,
                       abs_tol=BALANCE_TOLERANCE):
            raise DeliveryInfeasible(
                f'目标 {delivery.target} 到站权重与所需权重不符')


def _round(value):
    if abs(value) < BALANCE_TOLERANCE:
        return 0.0
    return round(value, 12)
