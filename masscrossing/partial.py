"""Raw-unit minimum-cost partial pairing with entropy-regularized matching.

Typical usage::

    from masscrossing.partial import RawCloud, PartialConfig, partial_pair

    sources = RawCloud(((0.0,), (4.0,)), (120.0, 80.0))
    targets = RawCloud(((0.0,), (4.0,), (8.0,)), (90.0, 110.0, 40.0))
    plan = partial_pair(
        sources, targets,
        attributes=(7.0, -2.0),
        retention_rates=(0.5, 0.8),
        shortage_rates=(1.0, 1.2, 0.7),
        config=PartialConfig(epsilon=0.5, tolerance=1e-9),
    )
    print(plan.target_report((7.0, -2.0)))
    print(plan.source_report((7.0, -2.0)))

The original normalized :func:`masscrossing.solve` mode is unchanged.
"""
from .partial_config import PartialConfig
from .partial_plan import (
    PartialPlan,
    SourceDispatch,
    TargetReceipt,
    partial_project,
    source_delivery,
    source_report,
    target_delivery,
    target_report,
)
from .partial_problem import PartialProblem, from_raw_clouds
from .partial_solver import solve_partial
from .raw import RawCloud, as_raw_cloud, rate_vector, raw_masses

__all__ = [
    'RawCloud',
    'MassCloud',
    'PartialCloud',
    'RawMassCloud',
    'as_raw_cloud',
    'PartialProblem',
    'PartialConfig',
    'PartialPlan',
    'TargetReceipt',
    'SourceDispatch',
    'from_raw_clouds',
    'partial_problem',
    'solve_partial',
    'partial_pair',
    'target_report',
    'source_report',
    'target_delivery',
    'source_delivery',
    'partial_project',
    'rate_vector',
    'raw_masses',
]

# Descriptive aliases for callers that prefer domain vocabulary.
MassCloud = RawCloud
PartialCloud = RawCloud
RawMassCloud = RawCloud
MassPairProblem = PartialProblem
RawProblem = PartialProblem
PartialSolverConfig = PartialConfig
PartialTransportPlan = PartialPlan
PartialTargetReport = TargetReceipt
PartialSourceReport = SourceDispatch


def partial_pair(source, target, attributes=None, *,
                 costs=None, retention_rates=0.0, shortage_rates=0.0,
                 config=None, epsilon=None, tolerance=None,
                 max_iterations=None):
    """Build, solve and (optionally) attach attribute delivery.

    ``source``/``target`` are :class:`RawCloud` instances.  Pass an explicit
    ``costs`` matrix to override square-Euclidean route rates.  ``rates``
    accept a scalar or one rate per point.

    When ``attributes`` is given the returned plan has already passed the
    convergence gate; call :meth:`PartialPlan.target_report` /
    :meth:`PartialPlan.source_report` for the delivery views.  Without
    attributes the converged plan itself is returned (a non-converged
    diagnostic plan is returned and raises when its views are consumed).
    """
    if config is None:
        config = PartialConfig(
            epsilon if epsilon is not None else 1.0,
            1e-8 if tolerance is None else tolerance,
            5000 if max_iterations is None else max_iterations,
        )
    elif epsilon is not None or tolerance is not None or max_iterations is not None:
        from dataclasses import replace
        config = replace(
            config,
            **{name: value for name, value in (
                ('epsilon', epsilon), ('tolerance', tolerance),
                ('max_iterations', max_iterations)) if value is not None})

    source = as_raw_cloud(source)
    target = as_raw_cloud(target)
    if costs is None:
        problem = from_raw_clouds(
            source, target, retention_rates, shortage_rates)
    else:
        problem = PartialProblem(
            source, target, costs, retention_rates, shortage_rates)

    plan = solve_partial(problem, config)
    if attributes is not None:
        plan.require_converged()
        # Eagerly validate attribute length/finite-ness so a bad delivery
        # request fails with the plan rather than at first view access.
        plan.target_attributes(attributes)
    return plan


# Verb-named aliases.
solve_partial_pair = partial_pair
pair_raw_masses = partial_pair
partial_transport = solve_partial
solve_raw_partial = solve_partial
match_partial = solve_partial
partial_match = solve_partial
raw_partial_pair = solve_partial
target_view = target_report
source_view = source_report
target_summary = target_delivery
source_summary = source_delivery
