# Knjiznice: pip install numpy scipy
# Graf je lahko NetworkX Graph ali rustworkx PyGraph.

import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import lil_matrix


def gamma_12(G):
    """Vrne (gamma_12(G), S), kjer je S najmanjsa (1,2)-dominantna mnozica.

    Vozlisca zunaj S imajo vsaj enega soseda v S,
    vozlisca v S pa vsaj dva soseda v S.
    Pri rustworkx S vsebuje indekse vozlisc.
    Predpostavka: enostaven neusmerjen graf.
    """
    if hasattr(G, 'node_indices'):
        vertices = list(G.node_indices())  # rustworkx
    else:
        vertices = list(G.nodes())  # NetworkX

    n = len(vertices)
    if n == 0:
        return 0, set()

    index = {v: i for i, v in enumerate(vertices)}
    A = lil_matrix((n, n))

    # Za vsak v: vsota x_u po sosedih u >= 1 + x_v.
    for v in vertices:
        i = index[v]
        A[i, i] = -1
        for u in G.neighbors(v):
            A[i, index[u]] = 1

    result = milp(
        c=np.ones(n),  # minimiziramo stevilo izbranih vozlisc
        integrality=np.ones(n),
        bounds=Bounds(0, 1),
        constraints=LinearConstraint(A.tocsr(), 1, np.inf),
        options={'mip_rel_gap': 0.0},
    )

    if not result.success:
        raise RuntimeError(result.message)

    S = {v for v, x in zip(vertices, result.x) if x > 0.5}
    return len(S), S
