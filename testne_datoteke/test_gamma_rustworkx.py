import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import networkx as nx
import rustworkx as rx
from funkcija_gamma import gamma_12

def pretvori(G):
    H = rx.PyGraph(multigraph=False)
    # Podatki vozlisc niso enaki indeksom, da preverimo tudi to razliko.
    indeks = dict(zip(G.nodes(), H.add_nodes_from([f'v{v}' for v in G.nodes()])))
    H.add_edges_from_no_data([(indeks[u], indeks[v]) for u, v in G.edges()])
    return H


grafi = {
    'K4': (nx.complete_graph(4), 3),
    'K3,3': (nx.complete_bipartite_graph(3, 3), 4),
    'Prizma': (nx.circular_ladder_graph(3), 3),
    'Petersen': (nx.petersen_graph(), 5),
    'Franklin': (nx.LCF_graph(12, [5, -5], 6), 6),
}


def main():
    for ime, (G, pricakovano) in grafi.items():
        H = pretvori(G)
        vrednost_nx, _ = gamma_12(G)
        vrednost_rx, S = gamma_12(H)
        pravilno = S <= set(H.node_indices()) and vrednost_rx == len(S) and all(
            len(set(H.neighbors(v)) & S) >= (2 if v in S else 1)
            for v in H.node_indices()
        )
        print(f'\nGraf: {ime}')
        print(f'Gamma (NetworkX) = {vrednost_nx}')
        print(f'Gamma (rustworkx) = {vrednost_rx}')
        print(f'Mnozica S (rustworkx) = {sorted(S)}')
        print(f'Pravilno: {pravilno}')
        assert pravilno and vrednost_nx == vrednost_rx == pricakovano, f'Napaka pri grafu {ime}'

    print('\nVsi rustworkx testi so uspesno opravljeni!')


if __name__ == '__main__':
    main()
