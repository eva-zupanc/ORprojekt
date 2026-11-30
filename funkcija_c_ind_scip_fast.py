# Knjiznica: python -m pip install pyscipopt
from pyscipopt import Model, quicksum, SCIP_PARAMSETTING


def c_ind(G):
    """Vrne (|S|, S) za najvecji inducirani 2-regularni podgraf.

    Generiranje rezov (separation) je izklopljeno.
    Zahtevamo dokazano optimalno resitev, brez casovne omejitve.

    Deluje z enostavnimi kubicnimi grafi NetworkX in rustworkx.
    Pri rustworkx so elementi S indeksi vozlisc, ne njihove vrednosti.
    """
    if hasattr(G, 'node_indices'):
        vertices = list(G.node_indices())
    else:
        vertices = list(G.nodes())

    if not vertices:
        return 0, set()

    model = Model('c_ind')
    model.hideOutput()
    model.setSeparating(SCIP_PARAMSETTING.OFF)
    model.setRealParam('limits/gap', 0.0)
    model.setRealParam('limits/absgap', 0.0)

    x = {v: model.addVar(vtype='B') for v in vertices}

    for v in vertices:
        vsota = quicksum(x[u] for u in G.neighbors(v))
        model.addCons(vsota >= 2 * x[v])
        model.addCons(vsota + x[v] <= 3)

    model.setObjective(quicksum(x.values()), 'maximize')
    model.optimize()

    if model.getStatus() != 'optimal':
        raise RuntimeError(f'SCIP: {model.getStatus()}')

    S = {v for v in vertices if model.getVal(x[v]) > 0.5}
    return len(S), S
