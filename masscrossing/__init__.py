"""Finite entropic transport and coupling-based attribute mapping."""
from .cloud import Cloud
from .config import SolverConfig
from .divergence import divergence
from .partial import (
    PartialConfig,
    PartialPlan,
    PartialProblem,
    RawCloud,
    SourceDispatch,
    TargetReceipt,
    as_raw_cloud,
    from_raw_clouds,
    partial_pair,
    source_delivery,
    source_report,
    solve_partial,
    target_delivery,
    target_report,
)
from .problem import from_clouds, Problem
from .solve import solve
from .transfer import project

# Raw-mass partial pairing aliases (same implementation, vocabulary variants).
MassCloud = RawCloud
PartialCloud = RawCloud
RawMassCloud = RawCloud
PartialTransport = PartialPlan
PartialPairPlan = PartialPlan
solve_partial_pair = partial_pair
pair_partial = partial_pair
partial_solve = solve_partial
partial_transport = solve_partial
solve_raw_partial = solve_partial
match_partial = solve_partial
partial_match = solve_partial
target_view = target_report
source_view = source_report
