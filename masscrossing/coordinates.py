from math import isfinite

def coordinates(points):
    rows = tuple(tuple(map(float, row)) for row in points)
    if not rows or not rows[0] or any(len(row) != len(rows[0]) for row in rows):
        raise ValueError('expected a nonempty rectangular point cloud')
    if any(not isfinite(value) for row in rows for value in row):
        raise ValueError('nonfinite coordinates')
    return rows
