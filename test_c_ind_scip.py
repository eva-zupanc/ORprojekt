"""Preveri novi SCIP solver na osnovnih grafih in rezultatih ohlajanja."""
import ast
import csv
from pathlib import Path

import networkx as nx
import rustworkx as rx
from funkcija_c_ind_scip import c_ind


def preveri(G, pricakovano):
    vrednost, S = c_ind(G)
    V = set(G.node_indices() if hasattr(G, 'node_indices') else G.nodes())
    pravilno = (
        vrednost == pricakovano == len(S)
        and S <= V
        and all(len(set(G.neighbors(v)) & S) == 2 for v in S)
    )
    if not pravilno:
        raise AssertionError(f'c_ind={vrednost}, pricakovano={pricakovano}, S={S}')
    return vrednost


def pretvori(G):
    R = rx.PyGraph(multigraph=False)
    indeksi = {v: R.add_node(f'vozlisce_{v}') for v in G.nodes()}
    R.add_edges_from_no_data([(indeksi[u], indeksi[v]) for u, v in G.edges()])
    return R


def main():
    grafi = [
        ('K4', nx.complete_graph(4), 3),
        ('K3,3', nx.complete_bipartite_graph(3, 3), 4),
        ('Prizma', nx.circular_ladder_graph(3), 4),
        ('Petersen', nx.petersen_graph(), 6),
        ('Franklin', nx.LCF_graph(12, [5, -5], 6), 6),
    ]
    for ime, G, pricakovano in grafi:
        a = preveri(G, pricakovano)
        b = preveri(pretvori(G), pricakovano)
        print(f'{ime}: NetworkX={a}, rustworkx={b}, pravilno=True')

    pot = Path(__file__).resolve().parent / 'rezultati_ohlajanja.csv'
    if pot.exists():
        with pot.open(newline='', encoding='utf-8-sig') as f:
            st = 0
            for st, r in enumerate(csv.DictReader(f), 1):
                G = nx.from_graph6_bytes(r['graph6'].strip().encode('ascii'))
                pricakovano = int(ast.literal_eval(r['c_ind'])[0])
                a = preveri(G, pricakovano)
                b = preveri(pretvori(G), pricakovano)
                print(f'Ohlajanje {st}: n={len(G)}, NetworkX={a}, rustworkx={b}, pravilno=True')
        print(f'Preverjenih grafov iz ohlajanja: {st}')
    else:
        print('rezultati_ohlajanja.csv ni na voljo; testirani so samo osnovni grafi.')
    print('Vsi SCIP testi so uspesno opravljeni!')


if __name__ == '__main__':
    main()
