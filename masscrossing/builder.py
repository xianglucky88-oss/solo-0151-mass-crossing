"""Compile a delivery network into the dispatcher's linear program.

Decision variables

* ``e_{c,l}``: weight entering channel ``c`` under incoming label ``l``;
* ``d_{t,l}``: weight delivered to target ``t`` under arrival label ``l``.

A per-(station, label) balance row enforces that source weight plus forwarded
upstream weight equals the weight leaving through local channels and direct
target deliveries.  A channel forwards ``1 - retention`` of every entering
label's weight and may relabel it.  Target rows demand an exact total weight,
and capacity rows bound the sum of entering weights shared by all labels.
Fees and capacity occupancy are both computed from the entering weight.
"""
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CompiledColumn:
    kind: str          # 'channel' or 'target'
    name: str
    incoming: str
    arrival: str
    origin: str
    destination: str
    retention: float


@dataclass(frozen=True, slots=True)
class CompiledProgram:
    costs: tuple[float, ...]
    eq_rows: tuple[tuple[float, ...], ...]
    eq_rhs: tuple[float, ...]
    ub_rows: tuple[tuple[float, ...], ...]
    ub_rhs: tuple[float, ...]
    columns: tuple[CompiledColumn, ...]


def compile_program(network, labels_by_station):
    columns = []
    costs = []

    # Entering-weight columns: one per (channel, label present at its origin).
    for channel in network.channels:
        mapping = dict(channel.relabel)
        for label in labels_by_station.get(channel.source_station, ()):
            columns.append(CompiledColumn(
                'channel', channel.name, label, mapping.get(label, label),
                channel.source_station, channel.target_station, channel.retention))
            costs.append(channel.fee)

    # Delivery columns: one per (target, label that target is allowed to receive).
    for target in network.targets:
        for label in target.allowed_labels:
            columns.append(CompiledColumn(
                'target', target.station, label, label,
                target.station, target.station, 0.0))
            costs.append(0.0)

    variable_count = len(columns)
    eq_rows = []
    eq_rhs = []

    stations = sorted({source.station for source in network.sources}
                      | {target.station for target in network.targets}
                      | {channel.source_station for channel in network.channels}
                      | {channel.target_station for channel in network.channels})
    for station in stations:
        for label in labels_by_station.get(station, ()):
            row = [0.0] * variable_count
            for index, column in enumerate(columns):
                if column.kind == 'channel' and column.origin == station and column.incoming == label:
                    row[index] = 1.0
                elif column.kind == 'target' and column.origin == station and column.incoming == label:
                    row[index] = 1.0
                elif column.kind == 'channel' and column.destination == station and column.arrival == label:
                    row[index] = -(1.0 - column.retention)
            supply = sum(source.weight for source in network.sources
                         if source.station == station and source.label == label)
            eq_rows.append(tuple(row))
            eq_rhs.append(float(supply))

    # Every target receives exactly its required weight over allowed labels.
    for target in network.targets:
        row = [0.0] * variable_count
        for index, column in enumerate(columns):
            if column.kind == 'target' and column.name == target.station:
                row[index] = 1.0
        eq_rows.append(tuple(row))
        eq_rhs.append(float(target.required_weight))

    # Capacity is shared by all labels entering the same channel.
    ub_rows = []
    ub_rhs = []
    for channel in network.channels:
        row = [0.0] * variable_count
        for index, column in enumerate(columns):
            if column.kind == 'channel' and column.name == channel.name:
                row[index] = 1.0
        ub_rows.append(tuple(row))
        ub_rhs.append(float(channel.capacity))

    return CompiledProgram(tuple(costs), tuple(eq_rows), tuple(eq_rhs),
                           tuple(ub_rows), tuple(ub_rhs), tuple(columns))
