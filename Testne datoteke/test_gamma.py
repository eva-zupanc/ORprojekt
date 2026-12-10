import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import networkx as nx
from funkcija_gamma import gamma_12


grafi = {
    'K4': (nx.complete_graph(4), 3),
    'K3,3': (nx.complete_bipartite_graph(3, 3), 4),
    'Prizma': (nx.circular_ladder_graph(3), 3),
    'Petersen': (nx.petersen_graph(), 5),
    'Franklin': (nx.LCF_graph(12, [5, -5], 6), 6),
}

for ime, (G, pricakovano) in grafi.items():
    vrednost, S = gamma_12(G)
    pravilno = S <= set(G.nodes()) and vrednost == len(S) and all(
        len(set(G.neighbors(v)) & S) >= (2 if v in S else 1)
        for v in G.nodes()
    )
    print(f'\nGraf: {ime}')
    print(f'Gamma = {vrednost}')
    print(f'Mnozica S = {sorted(S)}')
    print(f'Pravilno: {pravilno}')
    assert pravilno and vrednost == pricakovano, f'Napaka pri grafu {ime}'

print('\nVsi testi so uspesno opravljeni!')
