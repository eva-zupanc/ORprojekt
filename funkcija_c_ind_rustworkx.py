# Knjiznice: pip install rustworkx scipy numpy

import numpy as np
from scipy.sparse import csr_matrix
from scipy.optimize import milp, Bounds, LinearConstraint
import rustworkx as rx

def c_ind(G):
    # Vozlišča v rustworkx so vedno zaporedni indeksi 0..n-1
    n = len(G)
    
    # Vnaprej pripravimo sezname za gradnjo matrike v CSR formatu
    # Vsaka vrstica bo imela največ 1 + max_degree elementov (v kubičnem grafu 4)
    rows = []
    cols = []
    data = []

    # Zgornji del matrike (omejitve >= 2x_v) in spodnji del (omejitve <= 3 - x_v)
    # Vnaprej pripravimo vektorja mej
    lower = np.zeros(2 * n)
    upper = np.full(2 * n, np.inf)
    
    # Nastavimo fiksne meje za spodnji del matrike
    upper[n:] = 3

    for v in range(n):
        # --- Zgornji del matrike (indeks vrstice = v) ---
        # Enačba: sum(x_u) - 2*x_v >= 0
        rows.append(v)
        cols.append(v)
        data.append(-2.0)
        
        # --- Spodnji del matrike (indeks vrstice = n + v) ---
        # Enačba: sum(x_u) + x_v <= 3  => x_v + sum(x_u) <= 3
        rows.append(n + v)
        cols.append(v)
        data.append(1.0)

        # Sosedje vozlišča v
        for u in G.neighbors(v):
            # Zgornji del: +1 za vsakega soseda
            rows.append(v)
            cols.append(u)
            data.append(1.0)
            
            # Spodnji del: +1 za vsakega soseda
            rows.append(n + v)
            cols.append(u)
            data.append(1.0)

    # Zgradimo CSR matriko neposredno iz seznamov
    A = csr_matrix((data, (rows, cols)), shape=(2 * n, n))

    # Klic reševalnika
    result = milp(
        c=-np.ones(n),
        integrality=np.ones(n),
        bounds=Bounds(0, 1),
        constraints=LinearConstraint(A, lower, upper)
    )

    if not result.success:
        raise RuntimeError(result.message)

    # Rezultat: ker so vozlišča 0..n-1, je S kar množica indeksov
    S = {v for v, x in enumerate(result.x) if x > 0.5}

    return len(S), S