def scatter(matrix, source, target):
    output = [[0.0]*target.size for _ in range(source.size)]
    for i, row in zip(source.indices, matrix):
        for j, weight in zip(target.indices, row):
            output[i][j] = weight
    return tuple(tuple(row) for row in output)
