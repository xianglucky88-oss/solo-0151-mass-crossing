"""Dense two-phase simplex for small linear programs.

Only the standard library is used.  The dispatcher in :mod:`masscrossing.dispatch`
generates equality rows (node balance, target demand) and upper-bound rows
(channel capacity); both are converted into a single wide tableau where slack
and artificial variables complete the initial basis.

The objective row is kept in equation form ``objective + d @ x = R`` with
every basic column zeroed.  For a minimization problem a positive ``d_j``
means raising that non-basic variable lowers the objective, so the entering
column is the first positive coefficient in both phases, and the usual
positive-entry ratio test selects the leaving row under Bland's rule.
"""

EPS = 1e-10
ZERO = 1e-13
# Ratio comparisons need a wider band than zero tests: a degenerate pivot
# computes as a tiny positive number rather than an exact zero and must still
# count as a tie for Bland's leaving-column rule.
RATIO_EPS = 1e-9


class LinearProgramInfeasible(ValueError):
    """Raised when phase one cannot drive every artificial variable to zero."""


def _clean(value):
    return 0.0 if abs(value) < ZERO else value


def _pivot(tableau, pivot_row, pivot_col):
    row = tableau[pivot_row]
    divisor = row[pivot_col]
    tableau[pivot_row] = [_clean(cell / divisor) for cell in row]
    normalized = tableau[pivot_row]
    for index, other in enumerate(tableau):
        if index == pivot_row:
            continue
        factor = other[pivot_col]
        if factor == 0.0:
            continue
        tableau[index] = [_clean(cell - factor * base)
                          for cell, base in zip(other, normalized)]


def _simplex(tableau, basis):
    """Run Bland-rule pivots.

    The objective row is stored in equation form ``objective + d @ x = R``
    with every basic column zeroed.  For minimization a positive ``d_j`` means
    raising the non-basic variable lowers the objective, so the first positive
    coefficient enters in both phases.
    """
    columns = len(tableau[0]) - 1
    while True:
        objective = tableau[-1]
        entering = next((col for col in range(columns) if objective[col] > EPS), None)
        if entering is None:
            return
        candidates = []
        for row_index in range(len(tableau) - 1):
            entry = tableau[row_index][entering]
            if entry <= EPS:
                continue
            candidates.append((tableau[row_index][-1] / entry, basis[row_index], row_index))
        if not candidates:
            raise ValueError('linear program is unbounded')
        minimum_ratio = min(ratio for ratio, _, _ in candidates)
        tied = [item for item in candidates if item[0] <= minimum_ratio + RATIO_EPS]
        # Bland's rule: among the minimum-ratio rows leave the smallest column.
        _, _, chosen_row = min(tied, key=lambda item: item[1])
        _pivot(tableau, chosen_row, entering)
        basis[chosen_row] = entering


def linprog_min(costs, eq_rows, eq_rhs, ub_rows, ub_rhs):
    """Minimize ``costs @ x`` subject to equalities and upper bounds.

    All right-hand sides must be non-negative.  Returns the optimal values of
    the original decision variables or raises :class:`LinearProgramInfeasible`.
    """
    costs = [float(value) for value in costs]
    variable_count = len(costs)
    if any(value < -EPS for value in (*eq_rhs, *ub_rhs)):
        raise ValueError('simplex requires non-negative right-hand sides')

    rows = [list(row) for row in eq_rows]
    rhs = [float(value) for value in eq_rhs]
    for row, bound in zip(ub_rows, ub_rhs):
        # A x <= b becomes A x + s = b; the positive slack starts basic.
        rows.append([float(value) for value in row])
        rhs.append(float(bound))
    if not rows:
        return [0.0] * variable_count

    eq_count = len(eq_rhs)
    slack_count = len(ub_rhs)
    artificial_count = eq_count
    width = variable_count + slack_count + artificial_count
    tableau = []
    basis = []
    for index, (row, bound) in enumerate(zip(rows, rhs)):
        line = [0.0] * (width + 1)
        line[:variable_count] = row
        line[-1] = bound
        if index < eq_count:
            artificial_col = variable_count + slack_count + index
            line[artificial_col] = 1.0
            basis.append(artificial_col)
        else:
            slack_col = variable_count + index - eq_count
            line[slack_col] = 1.0
            basis.append(slack_col)
        tableau.append(line)

    # Phase one minimizes the artificial sum w = sum_i a_i.  Substituting each
    # artificial row a_i = b_i - (its other terms) produces the equation
    # w + sum d_j x_j = sum b_i: variable and slack columns hold the constraint
    # coefficients, the right-hand side holds the initial artificial mass, and
    # the artificial unit columns read zero.  A positive d_j is an entering
    # variable; pivoting drives the right-hand side toward zero.
    phase_one = [0.0] * (width + 1)
    for index in range(artificial_count):
        artificial = tableau[index]
        for col in range(variable_count + slack_count):
            phase_one[col] = _clean(phase_one[col] + artificial[col])
        phase_one[-1] = _clean(phase_one[-1] + artificial[-1])
    tableau.append(phase_one)
    _simplex(tableau, basis)
    # A zero objective RHS alone does not prove feasibility when an artificial
    # variable remains basic: measure the artificial mass in the basis directly.
    artificial_mass = sum(tableau[row][-1] for row, col in enumerate(basis)
                          if col >= variable_count + slack_count)
    if artificial_mass > EPS:
        raise LinearProgramInfeasible('no routing satisfies every balance and reception rule')

    # Pivot any zero-valued basic artificial variable out of the basis.  If its
    # row collapsed to the artificial column alone, the constraint is redundant.
    redundant = set()
    for row_index, col in enumerate(basis):
        if col < variable_count + slack_count:
            continue
        line = tableau[row_index]
        entering = next((candidate for candidate in range(variable_count + slack_count)
                         if abs(line[candidate]) > EPS), None)
        if entering is None:
            redundant.add(row_index)
            continue
        _pivot(tableau, row_index, entering)
        basis[row_index] = entering
    if redundant:
        keep_rows = [index for index in range(len(tableau)) if index not in redundant]
        tableau = [tableau[index] for index in keep_rows]
        basis = [basis[index] for index in range(len(basis)) if index not in redundant]

    # Artificial columns are non-basic now and never needed again; drop them
    # so phase two cannot pivot back into an artificial variable.
    keep_cols = list(range(variable_count + slack_count)) + [width]
    tableau = [[line[col] for col in keep_cols] for line in tableau]

    # Phase two minimizes c @ x.  The initial row z - c @ x = 0 carries -c in
    # the variable columns; canonicalizing it against the feasible basis leaves
    # the same positive-coefficient entering rule as phase one.
    phase_two = [0.0] * (variable_count + slack_count + 1)
    phase_two[:variable_count] = [-cost for cost in costs]
    for row_index, col in enumerate(basis):
        factor = phase_two[col]
        if factor == 0.0:
            continue
        phase_two = [_clean(total - factor * cell)
                     for total, cell in zip(phase_two, tableau[row_index])]
    tableau[-1] = phase_two
    _simplex(tableau, basis)

    values = [0.0] * variable_count
    for row_index, col in enumerate(basis):
        if col < variable_count:
            values[col] = _clean(tableau[row_index][-1])
    return values
