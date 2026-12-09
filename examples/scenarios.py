from math import fsum, isclose

from masscrossing import Cloud, Problem, SolverConfig, from_clouds, project, solve
from masscrossing.partial import (
    PartialConfig,
    PartialProblem,
    RawCloud,
    solve_partial,
)
from masscrossing.barycenter import map_source
from masscrossing.conservation import attribute_balance
from masscrossing.divergence import divergence as distance
from masscrossing.marginals import marginals
from masscrossing.retention import retained_mass
from masscrossing.scan import sweep as scan
from masscrossing.transpose import reverse


def pair():
    return Cloud(((0,),(2,)),(1,1)),Cloud(((0,),(2,)),(1,1))


def summary(plan):
    return dict(steps=plan.progress.iterations, cost=round(plan.movement_cost,12),
                marginal_error=round(max(plan.progress.row_error,plan.progress.column_error),12))


def balanced():
    plan = solve(from_clouds(*pair()),SolverConfig(1))
    assert plan.progress.converged and 0 < plan.coupling[0][1] < plan.coupling[0][0]
    assert all(isclose(x,0.5) for margin in marginals(plan.coupling) for x in margin)
    return summary(plan)


def zero():
    src = Cloud(((0,),(6,),(12,)),(0,5,0))
    dst = Cloud(((4,),(8,)),(2,0))
    plan = solve(from_clouds(src,dst),SolverConfig(1))
    assert plan.coupling == ((0,0),(1,0),(0,0)) and project(plan,(9,6,3)) == (6,None)
    return plan.coupling


def scale():
    src,dst = pair()
    dst = Cloud(dst.points,(1e300,1e300))
    plan = solve(from_clouds(src,dst),SolverConfig(0.001))
    assert plan.progress.converged and plan.coupling == ((0.5,0),(0,0.5))
    return summary(plan)


def asymmetric():
    src = Cloud(((0,),(1,)),(2,1))
    dst = Cloud(((0,),(2,),(3,)),(2,3,1))
    problem = Problem(src,dst,((0,1,4),(2,0,7)))
    config = SolverConfig(1,1e-10)
    first, second = solve(problem,config),solve(reverse(problem),config)
    assert first.progress.converged and second.progress.converged
    assert all(abs(a-b)<1e-9 for row,col in zip(first.coupling,zip(*second.coupling)) for a,b in zip(row,col))
    return summary(first)


def strict():
    src,dst = pair()
    problem = Problem(src,dst,((0,3),(2,0)))
    loose,tight = [solve(problem,SolverConfig(1,tolerance=tol)) for tol in (0.02,0.00000001)]
    assert loose.progress.converged and tight.progress.converged and tight.progress.iterations > loose.progress.iterations
    return [summary(loose),summary(tight)]


def bounded():
    src,dst = pair()
    plan = solve(Problem(src,dst,((0,3),(2,0))),SolverConfig(1,max_iterations=1))
    assert not plan.progress.converged
    try:
        project(plan,(10,20))
    except ValueError:
        return summary(plan)
    raise AssertionError('non-converged transport was consumed')


def transfer():
    src,dst = pair()
    plan = solve(from_clouds(src,dst),SolverConfig(1))
    before,after,error = attribute_balance(plan,src,(0,100))
    values = project(plan,(0,100))
    assert before == 50 and error < 1e-8 and 0 < values[0] < values[1] < 100
    return {'before': before, 'after': round(after,12), 'mapped': [round(v,12) for v in values]}


def barycentric():
    src = Cloud(((0,),),(1,))
    dst = Cloud(((10,),(20,),(30,)),(1,3,0))
    plan = solve(from_clouds(src,dst),SolverConfig(1))
    mapped = map_source(plan,dst.points)
    assert isclose(mapped[0][0],17.5)
    return [[round(value,12) for value in point] for point in mapped]


def sweep():
    problem = from_clouds(*pair())
    outcomes = scan(problem,SolverConfig(1),(0.2,1,5))
    assert 0 <= outcomes[0][1].movement_cost < outcomes[1][1].movement_cost < outcomes[2][1].movement_cost
    edges,removed = retained_mass(outcomes[1][1],0.1)
    assert len(edges) == 2 and 0 < removed < 0.1
    return {'costs': [summary(plan) for _,plan in outcomes], 'removed': round(removed,12)}


def divergence():
    first,second = pair()
    shifted = Cloud(((1,),(3,)),second.weights)
    same = distance(first,second,SolverConfig(1))
    moved = distance(first,shifted,SolverConfig(1))
    assert abs(same) < 1e-12 and moved > 0.1
    return [round(same,12),round(moved,12)]


def partial():
    # Raw units (e.g. tons): warehouse stocks and destination demands are not
    # normalized and the two totals differ (200 source vs 240 target).
    source = RawCloud(((0,), (4,)), (120, 80))
    target = RawCloud(((0,), (4,), (8,), (0,)), (90, 110, 40, 0))
    retention_rates = (0.5, 0.8)
    shortage_rates = (1.0, 1.2, 0.7, 0.0)
    attributes = (7.0, -2.0)
    problem = PartialProblem.from_raw_clouds(
        source, target, retention_rates, shortage_rates)

    plan = solve_partial(problem, PartialConfig(epsilon=0.5, tolerance=1e-10,
                                                max_iterations=20000))
    assert plan.progress.converged
    receipts = plan.target_report(attributes)
    dispatches = plan.source_report(attributes)

    # Original-unit accounting: sent + retained == source mass.
    for dispatch, mass in zip(dispatches, source.masses):
        assert dispatch.sent <= mass + 1e-6
        assert isclose(dispatch.sent + dispatch.retained, mass, abs_tol=1e-6)
        assert isclose(dispatch.sent_attribute + dispatch.retained_attribute,
                       attributes[dispatch.index] * mass, abs_tol=1e-6)
    # Received + shortage == target demand; the zero-mass target stays empty.
    for receipt, demand in zip(receipts, target.masses):
        assert receipt.received <= demand + 1e-6
        assert isclose(receipt.received + receipt.shortage, demand, abs_tol=1e-6)
        if demand == 0:
            assert receipt.received == 0.0 and receipt.attribute_mean is None
        else:
            assert receipt.attribute_mean is not None
            assert isclose(receipt.attribute_mean,
                           receipt.attribute_quantity / receipt.received,
                           abs_tol=1e-8)
    # Signed attribute quantities conserve the source attribute total.
    source_attribute_total = fsum(
        dispatch.sent_attribute + dispatch.retained_attribute
        for dispatch in dispatches)
    assert isclose(source_attribute_total,
                   fsum(a * m for a, m in zip(attributes, source.masses)),
                   abs_tol=1e-6)

    # Low temperature approaches the cheapest-lane partial dispatch:
    # source 0 (x=0) fills target 0 (demand 90) and retains 30;
    # source 1 (x=4) sends all 80 to target 1 (demand 110);
    # target 2 (x=8, demand 40) is short because its lane is expensive.
    tight = solve_partial(problem, PartialConfig(epsilon=0.02, tolerance=1e-10,
                                                 max_iterations=100000))
    assert tight.progress.converged
    assert isclose(tight.coupling[0][0], 90.0, abs_tol=1e-3)
    assert isclose(tight.coupling[1][1], 80.0, abs_tol=1e-3)
    assert isclose(tight.retained[0], 30.0, abs_tol=1e-3)
    assert isclose(tight.shortage[1], 30.0, abs_tol=1e-3)
    assert isclose(tight.shortage[2], 40.0, abs_tol=1e-3)
    assert isclose(tight.total_cost, 79.0, abs_tol=1e-2)

    # A budget-exhausted run is diagnostic only: attribute delivery refuses it.
    blocked = solve_partial(problem, PartialConfig(epsilon=0.5, max_iterations=1))
    assert not blocked.progress.converged
    try:
        blocked.target_report(attributes)
    except ValueError:
        pass
    else:
        raise AssertionError('non-converged partial plan was consumed')

    paired, retained_total, received, shortage_total = plan.mass_balance()
    return {
        'iterations': plan.progress.iterations,
        'marginal_error': round(max(plan.progress.row_error,
                                    plan.progress.column_error), 12),
        'totals': {
            'source_mass': sum(source.masses),
            'target_mass': sum(target.masses),
            'paired': round(paired, 6),
            'retained': round(retained_total, 6),
            'shortage': round(shortage_total, 6),
        },
        'costs': {
            'route': round(plan.route_cost, 6),
            'retention': round(plan.retention_cost, 6),
            'shortage': round(plan.shortage_cost, 6),
            'total': round(plan.total_cost, 6),
        },
        'targets': [
            {
                'index': r.index,
                'received': round(r.received, 6),
                'shortage': round(r.shortage, 6),
                'attribute_mean': None if r.attribute_mean is None
                else round(r.attribute_mean, 6),
            }
            for r in receipts
        ],
        'sources': [
            {
                'index': d.index,
                'sent': round(d.sent, 6),
                'retained': round(d.retained, 6),
                'sent_attribute': round(d.sent_attribute, 6),
                'retained_attribute': round(d.retained_attribute, 6),
            }
            for d in dispatches
        ],
        'tight_lanes': [[round(value, 4) for value in row]
                        for row in tight.coupling],
    }
