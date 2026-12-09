"""Log-domain solver for raw-mass minimum-cost partial pairing.

The partial problem is lifted to a balanced entropic transport on an
augmented matrix with two slack nodes:

* one dummy target column per source: its edge carries the source retention
  rate and the flow is the mass kept at that source;
* one dummy source row per target: its edge carries the target shortage rate
  and the flow is the unmet demand of that target;
* a dummy-dummy edge closes the balance and carries the paired total.

The augmented marginals are the raw original masses (plus the opposite side
totals on the dummy nodes), so the whole solve reuses the project's
log-domain Sinkhorn 口径 (:func:`masscrossing.kernel.log_kernel`,
:func:`masscrossing.dual.updates`, :func:`masscrossing.density.density`,
:class:`masscrossing.progress.Progress`).  The top-left real-real block is the
delivered pairing in original units; retention and shortage are then reported
by mass balance against the raw caps.

Zero-mass points are excluded from the active augmented solve and scattered
back onto the original coordinates.
"""
from itertools import islice
from math import fsum, log

from .active import ActiveMass
from .density import density
from .dual import updates
from .entropy import entropy
from .kernel import log_kernel
from .marginals import marginals
from .partial_plan import PartialPlan
from .progress import Progress
from .residual import residual


def _active_indices(masses):
    return tuple(i for i, value in enumerate(masses) if value > 0)


def augmented_problem(problem, source_idx, target_idx):
    """Build augmented costs and raw log-marginals for the active support."""
    n_a = len(source_idx)
    m_a = len(target_idx)
    total_source = fsum(problem.source.masses)
    total_target = fsum(problem.target.masses)

    costs = [[0.0] * (m_a + 1) for _ in range(n_a + 1)]
    for i, full_i in enumerate(source_idx):
        for j, full_j in enumerate(target_idx):
            costs[i][j] = problem.costs[full_i][full_j]
        costs[i][m_a] = problem.retention_rates[full_i]
    for j, full_j in enumerate(target_idx):
        costs[n_a][j] = problem.shortage_rates[full_j]
    costs[n_a][m_a] = 0.0

    row_marginals = tuple(problem.source.masses[i] for i in source_idx) + (total_target,)
    col_marginals = tuple(problem.target.masses[j] for j in target_idx) + (total_source,)

    row_active = ActiveMass(
        indices=tuple(range(n_a + 1)),
        logarithms=tuple(log(value) for value in row_marginals),
        size=n_a + 1,
    )
    col_active = ActiveMass(
        indices=tuple(range(m_a + 1)),
        logarithms=tuple(log(value) for value in col_marginals),
        size=m_a + 1,
    )
    return tuple(tuple(row) for row in costs), row_active, col_active


def solve_partial(problem, config):
    """Solve a :class:`PartialProblem`; returns a diagnostic or valid plan."""
    source = problem.source
    target = problem.target
    source_idx = _active_indices(source.masses)
    target_idx = _active_indices(target.masses)
    if not source_idx or not target_idx:
        raise ValueError('partial pairing requires positive mass on both sides')

    aug_costs, aug_source, aug_target = augmented_problem(
        problem, source_idx, target_idx)
    kernel = log_kernel(aug_costs, aug_source, aug_target, config.epsilon)

    partial = None
    progress = None
    for step, (left, right) in enumerate(
            islice(updates(kernel, aug_source, aug_target),
                   config.max_iterations), 1):
        partial = density(kernel, left, right)
        progress = Progress(
            step, *residual(partial, aug_source, aug_target), config.tolerance)
        if progress.converged:
            break

    n_a = len(source_idx)
    m_a = len(target_idx)
    real_block = tuple(tuple(partial[i][j] for j in range(m_a))
                       for i in range(n_a))
    slack_retention = tuple(partial[i][m_a] for i in range(n_a))
    slack_shortage = tuple(partial[n_a][j] for j in range(m_a))

    # Scatter the real block back onto the complete original coordinates.
    coupling = [[0.0] * len(target.points) for _ in source.points]
    for i, full_i in enumerate(source_idx):
        for j, full_j in enumerate(target_idx):
            coupling[full_i][full_j] = real_block[i][j]
    coupling = tuple(tuple(row) for row in coupling)

    row_totals, col_totals = marginals(coupling)
    # Accounting residuals in original units; these match the slack edges of
    # the augmented solve within the reported marginal tolerance.
    retained = tuple(source.masses[i] - row_totals[i]
                     for i in range(len(source.points)))
    shortage = tuple(target.masses[j] - col_totals[j]
                     for j in range(len(target.points)))

    route_cost = fsum(
        weight * price
        for row, prices in zip(coupling, problem.costs)
        for weight, price in zip(row, prices))
    retention_cost = fsum(
        fee * amount for fee, amount in zip(problem.retention_rates, retained))
    shortage_cost = fsum(
        fee * amount for fee, amount in zip(problem.shortage_rates, shortage))
    regularized_cost = route_cost - config.epsilon * entropy(coupling)

    return PartialPlan(
        coupling=coupling,
        retained=retained,
        shortage=shortage,
        progress=progress,
        epsilon=config.epsilon,
        route_cost=route_cost,
        retention_cost=retention_cost,
        shortage_cost=shortage_cost,
        total_cost=route_cost + retention_cost + shortage_cost,
        regularized_cost=regularized_cost,
        source_masses=source.masses,
        target_masses=target.masses,
        slack_retention=slack_retention,
        slack_shortage=slack_shortage,
    )
