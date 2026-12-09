"""Label bookkeeping across stations and channel relabel maps."""


def station_labels(network):
    """Return the labels reachable at every station.

    Source labels seed their hand-in station.  A channel passes an incoming
    label on under its relabel output, or under the same label when the channel
    declares no mapping for it.  The fixed point is reached by iterating until
    no station gains another label.
    """
    labels = {}
    for source in network.sources:
        labels.setdefault(source.station, set()).add(source.label)
    relabels = {channel.name: dict(channel.relabel) for channel in network.channels}
    while True:
        changed = False
        for channel in network.channels:
            incoming = labels.get(channel.source_station, set())
            mapping = relabels[channel.name]
            outgoing = {mapping.get(label, label) for label in incoming}
            current = labels.setdefault(channel.target_station, set())
            new_labels = outgoing - current
            if new_labels:
                current.update(new_labels)
                changed = True
        if not changed:
            return {station: tuple(sorted(values)) for station, values in labels.items()}


def required_relabels(network, labels_by_station):
    """Validate that every relabel input is a label present at the channel's origin."""
    for channel in network.channels:
        mapping = dict(channel.relabel)
        available = set(labels_by_station.get(channel.source_station, ()))
        unknown = set(mapping) - available
        if unknown:
            raise ValueError(
                f'channel {channel.name} relabels labels that never arrive: '
                + ', '.join(sorted(unknown)))
