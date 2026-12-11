"""Preveri SCIP brez rezov na osnovnih in vecjih kubicnih grafih."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import networkx as nx
import rustworkx as rx
from funkcija_c_ind import c_ind
from primerjava_solverjev import c_ind_highs, grafi


def preveri(G, pricakovano):
    c, S = c_ind(G)
    V = set(G.node_indices() if hasattr(G, 'node_indices') else G.nodes())
    if not (c == pricakovano == len(S) and S <= V and
            all(len(set(G.neighbors(v)) & S) == 2 for v in S)):
        raise AssertionError(f'c_ind={c}, pricakovano={pricakovano}, S={S}')
    return c


def pretvori(G):
    R = rx.PyGraph(multigraph=False)
    indeksi = {v: R.add_node(f'vozlisce_{v}') for v in G.nodes()}
    R.add_edges_from_no_data([(indeksi[u], indeksi[v]) for u, v in G.edges()])
    return R


def main():
    osnovni = [
        ('K4', nx.complete_graph(4), 3),
        ('K3,3', nx.complete_bipartite_graph(3, 3), 4),
        ('Prizma', nx.circular_ladder_graph(3), 4),
        ('Petersen', nx.petersen_graph(), 6),
        ('Franklin', nx.LCF_graph(12, [5, -5], 6), 6),
    ]
    pot = Path(__file__).resolve().parent.parent / 'rezultati' / 'rezultati_ohlajanja.csv'
    if not pot.is_file():
        raise FileNotFoundError(f'Manjka datoteka {pot.name}')
    podatki = osnovni + list(grafi(True))
    for i, (ime, G, pricakovano) in enumerate(podatki, 1):
        if not nx.is_connected(G) or any(d != 3 for _, d in G.degree()):
            raise ValueError(f'{ime}: graf ni povezan in kubicen')
        ref, _ = c_ind_highs(G)
        if pricakovano is not None and ref != pricakovano:
            raise AssertionError(f'{ime}: HiGHS={ref}, shranjeno={pricakovano}')
        a = preveri(G, ref)
        b = preveri(pretvori(G), ref)
        print(f'{i}/{len(podatki)} {ime}: HiGHS={ref}, NetworkX={a}, rustworkx={b}, pravilno=True', flush=True)
    print(f'Preverjenih grafov: {len(podatki)}')
    print('Vsi testi glavne funkcije c_ind so uspesno opravljeni!')


if __name__ == '__main__':
    main()
