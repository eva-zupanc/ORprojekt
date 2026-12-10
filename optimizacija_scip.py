"""Primerjava nastavitev SCIP na istih grafih; ne spreminja obstojece kode."""
import argparse
import csv
import random
from pathlib import Path
from statistics import median
from time import perf_counter

import networkx as nx
from pyscipopt import Model, quicksum, SCIP_PARAMSETTING as P
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / 'Testne datoteke'))

from primerjava_solverjev import grafi, c_ind_highs

MAPA = Path(__file__).resolve().parent
NASTAVITVE = ('default', 'fast_presolve', 'fast_heuristics',
              'aggressive_heuristics', 'separation_off')


def c_ind_nastavitve(G, nastavitev='default'):
    model = Model('c_ind')
    model.hideOutput()
    if nastavitev == 'fast_presolve':
        model.setPresolve(P.FAST)
    elif nastavitev == 'fast_heuristics':
        model.setHeuristics(P.FAST)
    elif nastavitev == 'aggressive_heuristics':
        model.setHeuristics(P.AGGRESSIVE)
    elif nastavitev == 'separation_off':
        model.setSeparating(P.OFF)
    elif nastavitev != 'default':
        raise ValueError(nastavitev)
    model.setRealParam('limits/gap', 0.0)
    model.setRealParam('limits/absgap', 0.0)
    x = {v: model.addVar(vtype='B') for v in G.nodes()}
    for v in G.nodes():
        s = quicksum(x[u] for u in G.neighbors(v))
        model.addCons(s >= 2*x[v])
        model.addCons(s + x[v] <= 3)
    model.setObjective(quicksum(x.values()), 'maximize')
    model.optimize()
    if model.getStatus() != 'optimal':
        raise RuntimeError(f'{nastavitev}: {model.getStatus()}')
    S = {v for v in x if model.getVal(x[v]) > .5}
    return len(S), S


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--ponovitve', type=int, default=3)
    parser.add_argument('--brez-vecjih', action='store_true')
    args = parser.parse_args()
    if args.ponovitve < 1:
        parser.error('Potrebna je vsaj ena ponovitev.')
    podatki = list(grafi(not args.brez_vecjih))
    rng = random.Random(2026)
    for nastavitev in NASTAVITVE:
        c_ind_nastavitve(nx.complete_graph(4), nastavitev)
    # Izmerimo vsak graf z vsako nastavitvijo v nakljucnem vrstnem redu.
    vrstice = []
    for i, (ime, G, pricakovano) in enumerate(podatki, 1):
        if not nx.is_connected(G) or any(d != 3 for _, d in G.degree()):
            raise ValueError(f'{ime}: ni povezan kubicen graf')
        # Neodvisna referenca tudi za nakljucne grafe, izven meritev SCIP.
        ref, _ = c_ind_highs(G)
        if pricakovano is not None and ref != pricakovano:
            raise ValueError(f'{ime}: napacen shranjeni rezultat')
        meritve = {s: [] for s in NASTAVITVE}
        for ponovitev in range(1, args.ponovitve + 1):
            vrstni_red = list(NASTAVITVE)
            rng.shuffle(vrstni_red)
            for s in vrstni_red:
                t = perf_counter()
                c, S = c_ind_nastavitve(G, s)
                cas = perf_counter() - t
                if c != ref or len(S) != c or not all(d == 2 for _, d in G.subgraph(S).degree()):
                    raise ValueError(f'{ime}: napacen rezultat pri {s}')
                meritve[s].append(cas)
                vrstice.append((ime, len(G), s, ponovitev, c, cas))
        print(f'{i}/{len(podatki)} {ime}: ' + ', '.join(f'{s}={median(t):.4f}s' for s,t in meritve.items()), flush=True)
    with (MAPA/'Testne datoteke'/'rezultati_nastavitev_scip.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['graf','n','nastavitev','ponovitev','c_ind','cas_s'])
        w.writerows(vrstice)
    skupaj = {}
    for s in NASTAVITVE:
        skupaj[s] = sum(median([r[5] for r in vrstice if r[0] == ime and r[2] == s]) for ime, _, _ in podatki)
    print('\nVsota median casov po grafih:')
    for s in sorted(skupaj, key=skupaj.get):
        print(f'{s}: {skupaj[s]:.4f} s; faktor proti default: {skupaj["default"]/skupaj[s]:.2f}x')
    print('Vse optimalne vrednosti se ujemajo s HiGHS.')
    print('Rezultati: Testne datoteke/rezultati_nastavitev_scip.csv')


if __name__ == '__main__':
    main()
