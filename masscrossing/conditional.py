from math import fsum

def conditionals(rows):
    for row in rows:
        total = fsum(row)
        yield tuple(x/total for x in row) if total else None
