# Knjiznice: python -m pip install networkx scipy numpy
import ast
import csv
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import networkx as nx
from funkcija_gamma import gamma_12
from funkcija_c_ind_networkx import c_ind

MAPA = Path(__file__).resolve().parent.parent
VHOD = MAPA / 'rezultati' / 'rezultati_ohlajanja.csv'
IZHOD = MAPA / 'rezultati' / 'rezultati_gamma.csv'

def main():
    with VHOD.open(encoding='utf-8-sig', newline='') as f:
        vrstice = list(csv.DictReader(f))
    if not vrstice:
        raise ValueError('Vhodni CSV je prazen.')

    rezultati = []
    for i, r in enumerate(vrstice, start=1):
        # Iz zapisa graph6 obnovimo isti graf (do preimenovanja vozlisc).
        G = nx.from_graph6_bytes(r['graph6'].strip().encode('ascii'))
        n = G.number_of_nodes()
        if n != int(r['n']) or not nx.is_connected(G) or any(d != 3 for _, d in G.degree()):
            raise ValueError(f'Neveljaven kubicen graf v vrstici {i}.')

        # Ponovno izracunamo c_ind in preverimo shranjeni rezultat.
        c, S_c = c_ind(G)
        c_csv = ast.literal_eval(r['c_ind'])
        c_csv = c_csv[0] if isinstance(c_csv, (tuple, list)) else c_csv
        if c != c_csv or c - n / 2 != float(r['delta']):
            raise ValueError(f'Neujemanje c_ind ali delta v vrstici {i}.')
        if len(S_c) != c or any(d != 2 for _, d in G.subgraph(S_c).degree()):
            raise ValueError(f'Neveljavna mnozica za c_ind v vrstici {i}.')

        gama, S = gamma_12(G)
        if len(S) != gama or not all(
            len(set(G.neighbors(v)) & S) >= (2 if v in S else 1)
            for v in G
        ):
            raise ValueError(f'Neveljavna dominantna mnozica v vrstici {i}.')

        rezultati.append({
            'graf': i, 'n': n, 'seme': r['seme'],
            'c_ind': c, 'delta': c - n // 2,
            'gamma_12': gama, 'gamma_minus_c_ind': gama - c,
            'S_gamma': sorted(S), 'graph6': r['graph6'],
        })
        print(f'{i}/{len(vrstice)}: n={n}, seme={r["seme"]}, '
              f'c_ind={c}, gamma={gama}, gamma-c_ind={gama-c}')

    # Izvirnega CSV ne spreminjamo; rezultat shranimo v loceno datoteko.
    with IZHOD.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rezultati[0]))
        writer.writeheader()
        writer.writerows(rezultati)

    print('\nPOVZETEK ZA GRAFE Z NAJMANJSO DELTO PRI VSAKEM n:')
    for n in sorted({r['n'] for r in rezultati}):
        skupina = [r for r in rezultati if r['n'] == n]
        d = min(r['delta'] for r in skupina)
        najboljsi = [r for r in skupina if r['delta'] == d]
        game = sorted({r['gamma_12'] for r in najboljsi})
        print(f'n={n}: delta={d}, c_ind={n//2+d}, gamma={game}, '
              f'stevilo grafov={len(najboljsi)}')
    print('\nStevilo grafov z gamma > c_ind:',
          sum(r['gamma_minus_c_ind'] > 0 for r in rezultati))
    print('Stevilo grafov z gamma = c_ind:',
          sum(r['gamma_minus_c_ind'] == 0 for r in rezultati))
    print('Stevilo grafov z gamma < c_ind:',
          sum(r['gamma_minus_c_ind'] < 0 for r in rezultati))
    print(f'Rezultati shranjeni v {IZHOD.name}')


if __name__ == '__main__':
    main()
