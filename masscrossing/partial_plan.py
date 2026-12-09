"""Delivered partial pairing plan and its target/source accountability views."""
from collections.abc import Mapping
from dataclasses import dataclass
from math import fsum, isfinite

from .marginals import marginals


def _check_attributes(attributes, count):
    values = tuple(map(float, attributes))
    if len(values) != count or not all(map(isfinite, values)):
        raise ValueError('one finite attribute per source point required')
    return values


class _Record(Mapping):
    """Frozen result record that also supports mapping-style access."""

    _aliases: dict[str, str] = {}

    def __getitem__(self, key):
        if key in self.__dataclass_fields__:
            return getattr(self, key)
        canonical = self._aliases.get(key)
        if canonical is not None:
            return getattr(self, canonical)
        raise KeyError(key)

    def __iter__(self):
        return iter(self.__dataclass_fields__)

    def __len__(self):
        return len(self.__dataclass_fields__)

    def as_dict(self):
        return {name: getattr(self, name) for name in self.__dataclass_fields__}


@dataclass(frozen=True)
class TargetReceipt(_Record):
    """What one target received, still lacks, and the attribute of receipts."""

    index: int
    received: float
    shortage: float
    attribute_quantity: float
    attribute_mean: float | None

    _aliases = {
        'received_mass': 'received',
        'delivered': 'received',
        'shortfall': 'shortage',
        'missing': 'shortage',
        'attribute': 'attribute_mean',
        'mean': 'attribute_mean',
        'average_attribute': 'attribute_mean',
        'attribute_total': 'attribute_quantity',
        'signed_attribute': 'attribute_quantity',
    }


@dataclass(frozen=True)
class SourceDispatch(_Record):
    """What one source sent and retained, with signed attribute quantities."""

    index: int
    sent: float
    retained: float
    sent_attribute: float
    retained_attribute: float

    _aliases = {
        'sent_mass': 'sent',
        'dispatched': 'sent',
        'retained_mass': 'retained',
        'holdback': 'retained',
        'sent_signed_attribute': 'sent_attribute',
        'retained_signed_attribute': 'retained_attribute',
    }


@dataclass(frozen=True)
class PartialPlan:
    coupling: tuple[tuple[float, ...], ...]
    retained: tuple[float, ...]
    shortage: tuple[float, ...]
    progress: object
    epsilon: float
    route_cost: float
    retention_cost: float
    shortage_cost: float
    total_cost: float
    regularized_cost: float
    source_masses: tuple[float, ...]
    target_masses: tuple[float, ...]
    slack_retention: tuple[float, ...] = ()
    slack_shortage: tuple[float, ...] = ()

    def require_converged(self):
        if not self.progress.converged:
            raise ValueError('partial transport did not meet marginal tolerance')

    @property
    def sent(self):
        """Per-source sent mass (row sums of the real coupling)."""
        rows, _ = marginals(self.coupling)
        return rows

    @property
    def received(self):
        """Per-target received mass (column sums of the real coupling)."""
        _, columns = marginals(self.coupling)
        return columns

    def target_attributes(self, attributes):
        """Target-side conditional attribute means; empty (None) for zero receipts."""
        self.require_converged()
        values = _check_attributes(attributes, len(self.coupling))
        result = []
        for j, column in enumerate(zip(*self.coupling)):
            total = fsum(column)
            if total == 0.0:
                result.append(None)
            else:
                result.append(fsum(a * weight for a, weight in zip(values, column)) / total)
        return tuple(result)

    def target_report(self, attributes):
        """Per-target received mass, shortage and received-part attribute mean."""
        self.require_converged()
        values = _check_attributes(attributes, len(self.coupling))
        _, columns = marginals(self.coupling)
        records = []
        for j, (received, demand) in enumerate(zip(columns, self.target_masses)):
            quantity = fsum(a * self.coupling[i][j]
                            for i, a in enumerate(values))
            mean = None if received == 0.0 else quantity / received
            records.append(TargetReceipt(
                index=j,
                received=received,
                shortage=demand - received,
                attribute_quantity=quantity,
                attribute_mean=mean,
            ))
        return tuple(records)

    def source_attribute_quantities(self, attributes):
        """Per-source ``(sent signed attribute, retained signed attribute)``."""
        self.require_converged()
        values = _check_attributes(attributes, len(self.coupling))
        return tuple(
            (values[i] * self.sent[i], values[i] * self.retained[i])
            for i in range(len(self.coupling))
        )

    def source_report(self, attributes):
        """Per-source sent/retained mass and their signed attribute quantities."""
        self.require_converged()
        values = _check_attributes(attributes, len(self.coupling))
        sent_rows = self.sent
        records = []
        for i, supply in enumerate(self.source_masses):
            sent = sent_rows[i]
            retained = self.retained[i]
            records.append(SourceDispatch(
                index=i,
                sent=sent,
                retained=retained,
                sent_attribute=values[i] * sent,
                retained_attribute=values[i] * retained,
            ))
        return tuple(records)

    def mass_balance(self):
        """Return ``(sent_total, retained_total, received_total, shortage_total)``."""
        rows, columns = marginals(self.coupling)
        return (fsum(rows), fsum(self.retained),
                fsum(columns), fsum(self.shortage))


def target_report(plan, attributes):
    return plan.target_report(attributes)


def source_report(plan, attributes):
    return plan.source_report(attributes)


def target_delivery(plan, attributes):
    """Plain tuples ``(received, shortage, attribute_mean)`` per target.

    ``attribute_mean`` is ``None`` for a target that received no mass.
    """
    return tuple(
        (record.received, record.shortage, record.attribute_mean)
        for record in plan.target_report(attributes)
    )


def source_delivery(plan, attributes):
    """Plain tuples ``(sent, retained, sent_attribute, retained_attribute)``."""
    return tuple(
        (record.sent, record.retained,
         record.sent_attribute, record.retained_attribute)
        for record in plan.source_report(attributes)
    )


def partial_project(plan, attributes):
    """Functional counterpart of :meth:`PartialPlan.target_attributes`."""
    return plan.target_attributes(attributes)
