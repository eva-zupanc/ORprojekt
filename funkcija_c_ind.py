# Knjiznice: pip install networkx scipy numpy

import networkx as nx
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import csr_matrix, identity, vstack


def c_ind(G):
    """
    Vrne (|S|, S), kjer je S najvecja podmnozica vozlisc z omejitvami:
      - vsako vozlisce v S ima vsaj 2 soseda v S   (deg_S(v) >= 2 x_v)
      - deg_S(v) + x_v <= 3 za vsako vozlisce v    (torej kubicni graf: induciran podgraf)
    Matriko zgradimo vektorsko (brez lil_matrix), kar je pri majhnih grafih
    bistveno hitrejse.
    """
    vertices = list(G.nodes())
    n = len(vertices)

    Adj = csr_matrix(
        nx.to_scipy_sparse_array(G, nodelist=vertices, dtype=np.int8),
        dtype=float,
    )
    I = identity(n, format="csr")
    A = vstack([Adj - 2 * I, Adj + I], format="csr")

    lower = np.concatenate([np.zeros(n), np.full(n, -np.inf)])
    upper = np.concatenate([np.full(n, np.inf), np.full(n, 3.0)])

    result = milp(
        c=-np.ones(n),
        integrality=np.ones(n),
        bounds=Bounds(0, 1),
        constraints=LinearConstraint(A, lower, upper),
    )

    if not result.success:
        raise RuntimeError(result.message)

    S = {v for v, x in zip(vertices, result.x) if x > 0.5}
    return len(S), S