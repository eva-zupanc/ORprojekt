"""Primerjava HiGHS in SCIP za c_ind na istih kubicnih grafih.

Zagon: python primerjava_solverjev.py
Dodatni vecji nakljucni grafi: python primerjava_solverjev.py --vecji
Samo HiGHS (brez SCIP): python primerjava_solverjev.py --samo-highs
"""
import argparse
import ast
import csv
from pathlib import Path
from time import perf_counter

import networkx as nx
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import csr_matrix, identity, vstack

MAPA = Path(__file__).resolve().parent.parent


def c_ind_highs(G):
    # Isti vektorski ILP kot v poslani funkcija_c_ind.py.
    V = list(G.nodes())
    n = len(V)
    Adj = csr_matrix(nx.to_scipy_sparse_array(G, nodelist=V), dtype=float)
    I = identity(n, format='csr')
    A = vstack([Adj - 2 * I, Adj + I], format='csr')
    rezultat = milp(
        c=-np.ones(n), integrality=np.ones(n), bounds=Bounds(0, 1),
        constraints=LinearConstraint(
            A, np.r_[np.zeros(n), np.full(n, -np.inf)],
            np.r_[np.full(n, np.inf), np.full(n, 3.0)]),
        options={'mip_rel_gap': 0.0})
    if not rezultat.success:
        raise RuntimeError(rezultat.message)
    S = {v for v, x in zip(V, rezultat.x) if x > 0.5}
    return len(S), S


def c_ind_scip(G):
    from pyscipopt import Model, quicksum
    model = Model('c_ind')
    model.hideOutput()
    model.setRealParam('limits/gap', 0.0)
    model.setRealParam('limits/absgap', 0.0)
    x = {v: model.addVar(vtype='B') for v in G.nodes()}
    for v in G.nodes():
        vsota = quicksum(x[u] for u in G.neighbors(v))
        model.addCons(vsota >= 2 * x[v])
        model.addCons(vsota + x[v] <= 3)
    model.setObjective(quicksum(x.values()), 'maximize')
    model.optimize()
    if model.getStatus() != 'optimal':
        raise RuntimeError(f'SCIP: {model.getStatus()}')
    S = {v for v in x if model.getVal(x[v]) > 0.5}
    return len(S), S


def izmeri(funkcija, G):
    zacetek = perf_counter()
    c, S = funkcija(G)
    cas = perf_counter() - zacetek
    if c != len(S) or not S.issubset(G.nodes()) or not all(
        d == 2 for _, d in G.subgraph(S).degree()
    ):
        raise ValueError('Neveljaven induciran podgraf!')
    return c, cas


def grafi(vecji):
    with (MAPA / 'rezultati' / 'rezultati_ohlajanja.csv').open(newline='', encoding='utf-8-sig') as f:
        for i, r in enumerate(csv.DictReader(f), 1):
            G = nx.from_graph6_bytes(r['graph6'].strip().encode('ascii'))
            yield f'ohlajanje_{i}', G, int(ast.literal_eval(r['c_ind'])[0])
    if vecji:
        for n in (40, 50, 60):
            for seme in (1, 2):
                G = nx.random_regular_graph(3, n, seed=seme)
                while not nx.is_connected(G):
                    G = nx.random_regular_graph(3, n, seed=seme + 100)
                    seme += 1
                yield f'nakljucni_{n}_{seme}', G, None


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--vecji', action='store_true')
    p.add_argument('--samo-highs', action='store_true')
    args = p.parse_args()
    if not args.samo_highs:
        try:
            import pyscipopt
        except ImportError:
            p.exit(1, 'Namesti SCIP: python -m pip install pyscipopt\n')
        # Ogrevanje izven meritev, da prvi uvoz ni del primerjave.
        izmeri(c_ind_scip, nx.complete_graph(4))
    izmeri(c_ind_highs, nx.complete_graph(4))
    skupaj_h = skupaj_s = 0.0
    st = 0
    ime = 'rezultati_solverjev_highs.csv' if args.samo_highs else 'rezultati_solverjev.csv'
    with (MAPA / 'Testne datoteke' / ime).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['graf', 'n', 'c_ind_highs', 'cas_highs_s', 'c_ind_scip', 'cas_scip_s'])
        for i, (oznaka, G, pricakovano) in enumerate(grafi(args.vecji), 1):
            if not nx.is_connected(G) or any(d != 3 for _, d in G.degree()):
                raise ValueError(f'{oznaka}: graf ni povezan kubicen graf')
            # Izmenicni vrstni red solverjev za manj sistematicne pristranskosti.
            cs, ts = None, None
            if not args.samo_highs and i % 2 == 0:
                cs, ts = izmeri(c_ind_scip, G)
                ch, th = izmeri(c_ind_highs, G)
            else:
                ch, th = izmeri(c_ind_highs, G)
                if not args.samo_highs:
                    cs, ts = izmeri(c_ind_scip, G)
            if pricakovano is not None and ch != pricakovano:
                raise ValueError(f'{oznaka}: HiGHS {ch}, stari rezultat {pricakovano}')
            if cs is not None and ch != cs:
                raise ValueError(f'{oznaka}: HiGHS {ch}, SCIP {cs}')
            w.writerow([oznaka, len(G), ch, f'{th:.9f}', cs, f'{ts:.9f}' if ts is not None else ''])
            f.flush()
            skupaj_h += th
            skupaj_s += ts or 0.0
            st += 1
            izpis_s = '' if ts is None else f', SCIP={ts:.4f} s'
            print(f'{i}: {oznaka}, n={len(G)}, c_ind={ch}, HiGHS={th:.4f} s{izpis_s}', flush=True)
    print(f'\nPreverjenih grafov: {st}')
    print(f'HiGHS skupaj: {skupaj_h:.4f} s')
    if not args.samo_highs:
        print(f'SCIP skupaj: {skupaj_s:.4f} s')
        if st and min(skupaj_h, skupaj_s) > 0:
            hitrejsi = 'HiGHS' if skupaj_h < skupaj_s else 'SCIP'
            print(f'Hitrejsi: {hitrejsi} ({max(skupaj_h, skupaj_s) / min(skupaj_h, skupaj_s):.2f}x)')
        print('Vse optimalne vrednosti se ujemajo.')
    print(f'Rezultati shranjeni v {ime}')


if __name__ == '__main__':
    main()
