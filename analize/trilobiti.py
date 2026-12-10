"""Trilobiti po Erves in Tepeh (2026), razdelek 5, trditvi 5 in 6.
https://doi.org/10.1016/j.amc.2025.129700
Zagon: python trilobiti.py [--highs] [--max-n 60]
"""
import argparse
import csv
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import networkx as nx
from funkcija_gamma import gamma_12

MAPA = Path(__file__).resolve().parent.parent


def trilobit(n):
    """Vrne trilobit T_n za sodi n >= 10, z vozlisci 0,...,n-1."""
    if not isinstance(n, int) or n < 10 or n % 2:
        raise ValueError('n mora biti sodo celo stevilo, vsaj 10.')

    # T_10 je posebni primer; sicer n = 4k ali 4k + 2.
    k = 3 if n == 10 else n // 4
    G = nx.Graph()
    for pot in ('x', 'y', 'z'):
        nx.add_path(G, [(pot, i) for i in range(1, k + 1)])

    def trikotnik(i):
        G.add_edges_from([(('x', i), ('y', i)),
                          (('y', i), ('z', i)),
                          (('z', i), ('x', i))])

    def zvezda(oznaka, i):
        G.add_edges_from([((oznaka, i), (pot, i))
                          for pot in ('x', 'y', 'z')])

    if n == 10:
        trikotnik(1)
        trikotnik(k)
        zvezda('c', 2)
    elif n % 4 == 0:
        trikotnik(1)
        for i in range(2, k + 1):
            zvezda('c', i)
        zvezda('d', k)
    else:
        for i in range(1, k + 1):
            zvezda('c', i)
        zvezda('d', 1)
        zvezda('d', k)

    G = nx.convert_node_labels_to_integers(G, ordering='sorted')
    if (len(G) != n or not nx.is_connected(G)
            or nx.number_of_selfloops(G) or any(d != 3 for _, d in G.degree())):
        raise RuntimeError(f'Napacna konstrukcija T_{n}.')
    return G


def izracun(ime, G, c_ind):
    c, S = c_ind(G)
    gamma, D = gamma_12(G)
    n = len(G)
    if len(S) != c or not S <= set(G) or any(d != 2 for _, d in G.subgraph(S).degree()):
        raise RuntimeError(f'Napacna resitev c_ind za {ime}.')
    if len(D) != gamma or not D <= set(G) or any(
            len(set(G.neighbors(v)) & D) < 1 + (v in D) for v in G):
        raise RuntimeError(f'Napacna resitev gamma za {ime}.')
    return {'graf': ime, 'n': n, 'c_ind': c, 'gamma_12': gamma,
            'delta': c - n // 2, 'gamma_minus_c_ind': gamma - c,
            'S_c_ind': sorted(S), 'S_gamma': sorted(D),
            'graph6': nx.to_graph6_bytes(G, header=False).decode('ascii').strip()}


def najmanjse_delte():
    pot = MAPA / 'rezultati' / 'rezultati_ohlajanja.csv'
    delte = {}
    if pot.exists():
        with pot.open(encoding='utf-8-sig', newline='') as f:
            for r in csv.DictReader(f):
                n, d = int(r['n']), float(r['delta'])
                delte[n] = min(d, delte.get(n, d))
    return delte


def izris(rezultati, delte):
    import matplotlib.pyplot as plt
    t = [r for r in rezultati if r['graf'].startswith('T_')]
    f = rezultati[0]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot([r['n'] for r in t], [r['delta'] for r in t],
            marker='.', label='Trilobiti')
    if delte:
        ns = sorted(delte)
        ax.plot(ns, [delte[n] for n in ns], marker='o',
                label='Ohlajanje: najmanjša najdena delta')
    ax.scatter([f['n']], [f['delta']], marker='s', label='Franklinov graf', zorder=5)
    ax.set(xlabel='Število vozlišč n', ylabel=r'$\Delta(G)=c_{\mathrm{ind}}(G)-n/2$',
           title='Primerjava trilobitov, Franklinovega grafa in ohlajanja')
    ax.grid(alpha=.25)
    ax.legend()
    fig.tight_layout()
    mapa = MAPA / 'slike_rezultatov'
    mapa.mkdir(exist_ok=True)
    for ext in ('png', 'svg'):
        fig.savefig(mapa / f'06_primerjava_trilobitov.{ext}', dpi=200)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--highs', action='store_true', help='Uporabi referencni HiGHS namesto SCIP.')
    parser.add_argument('--max-n', type=int, default=60)
    args = parser.parse_args()
    if args.max_n < 10 or args.max_n % 2:
        parser.error('--max-n mora biti sodo stevilo, vsaj 10.')
    if args.highs:
        from funkcija_c_ind_networkx import c_ind
    else:
        from funkcija_c_ind import c_ind
    delte = najmanjse_delte()
    rezultati = [izracun('Franklin', nx.LCF_graph(12, [5, -5], 6), c_ind)]
    if (rezultati[0]['c_ind'], rezultati[0]['gamma_12']) != (6, 6):
        raise RuntimeError('Napacen rezultat za Franklinov graf.')
    for n in range(10, args.max_n + 1, 2):
        r = izracun(f'T_{n}', trilobit(n), c_ind)
        if (r['c_ind'], r['gamma_12']) != (n // 2 + 1, n // 2 + 2):
            raise RuntimeError(f'T_{n}: rezultat se ne ujema s trditvama 5 in 6.')
        rezultati.append(r)
        print(f"T_{n}: c_ind={r['c_ind']}, gamma={r['gamma_12']}, delta={r['delta']}, "
              f"delta ohlajanja={delte.get(n, '-')}", flush=True)
    with (MAPA / 'rezultati' / 'rezultati_trilobiti.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rezultati[0]))
        writer.writeheader()
        writer.writerows(rezultati)
    izris(rezultati, delte)
    print(f'Vseh {len(rezultati)-1} trilobitov se ujema s teorijo; Franklin: c_ind=6, gamma=6, delta=0.')
    print('Shranjeno: rezultati/rezultati_trilobiti.csv in slike_rezultatov/06_primerjava_trilobitov.*')


if __name__ == '__main__':
    main()
