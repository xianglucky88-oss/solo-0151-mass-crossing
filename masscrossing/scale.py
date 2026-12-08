from .logmath import logsumexp

def potential(lines, marginal, dual):
    return tuple(log_mass-logsumexp(k+v for k,v in zip(line,dual))
                 for line,log_mass in zip(lines,marginal))
