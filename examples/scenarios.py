from math import isclose

from masscrossing import (Channel, Cloud, DeliveryInfeasible, DeliveryNetwork,
                          Problem, SolverConfig, Source, Target, dispatch,
                          from_clouds, project, solve)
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


def routing():
    network = DeliveryNetwork(
        sources=(Source('entry','X',10),Source('entry','Y',6)),
        channels=(
            Channel('c1','entry','hub',14,5),
            Channel('c2','entry','hub',8,3,retention=0.25),
            Channel('c3','hub','trainA',12,0,relabel=(('Y','X'),)),
            Channel('c4','hub','trainA',10,0,relabel=(('Y','X'),)),
            Channel('c5','hub','trainB',4,0),
        ),
        targets=(Target('trainA',12,('X',)),Target('trainB',2,('Y',))),
    )
    plan = dispatch(network)
    assert isclose(plan.total_supply,16)
    assert isclose(plan.total_delivered + plan.total_retained,16)
    assert isclose(plan.usage('c2').used_capacity,8)
    assert isclose(plan.usage('c2').retained_weight,2)
    assert dict(plan.delivery('trainA').by_label) == {'X':12}
    assert dict(plan.delivery('trainB').by_label) == {'Y':2}
    return {
        'total_fee': round(plan.total_fee,12),
        'channels': {usage.channel: round(usage.used_capacity,12)
                     for usage in plan.channel_usage},
        'deliveries': {record.target: dict(record.by_label)
                       for record in plan.target_deliveries},
    }


def undeliverable():
    network = DeliveryNetwork(
        sources=(Source('entry','X',10),),
        channels=(Channel('only_link','entry','train',6,1),),
        targets=(Target('train',10,('X',)),),
    )
    try:
        dispatch(network)
    except DeliveryInfeasible as exc:
        return {'status': 'undeliverable', 'reason': str(exc)}
    raise AssertionError('capacity-blocked network was delivered')
