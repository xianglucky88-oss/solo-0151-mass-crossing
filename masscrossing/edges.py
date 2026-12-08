def edges(plan, minimum=0.0):
    plan.require_converged()
    if not 0 <= minimum <= 1:
        raise ValueError('invalid minimum edge mass')
    return tuple((i,j,value) for i,row in enumerate(plan.coupling)
                 for j,value in enumerate(row) if value > minimum)
