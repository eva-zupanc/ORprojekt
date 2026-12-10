"""Druzina H(k) po Knorju, Sedlar in Skrekovskem, definicija 5.
https://arxiv.org/html/2608.17851v2
Zagon: python novi_grafi.py [--highs] [--max-n 60]
"""
import argparse
import csv
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import networkx as nx
from trilobiti import izracun, najmanjse_delte

MAPA = Path(__file__).resolve().parent.parent


def graf_H(k):
    """H(k), k >= 1, ima 16 + 4*k vozlisc (oznacena od 0 naprej)."""
    if not isinstance(k, int) or k < 1:
        raise ValueError('k mora biti pozitivno celo stevilo.')
    G = nx.Graph()
    def u(j, i):
        return ('u', j, i)

    # Levi K2,3 in tri vzporedne poti s srediscem v vsaki plasti.
    for j in range(1, 4):
        for a in (('a', 1), ('a', 2)):
            G.add_edge(a, u(j, 0))
        for i in range(1, k + 2):
            G.add_edge(u(j, i - 1), u(j, i))
            if i <= k:
                G.add_edge(('m', i), u(j, i))

    # Dva trikotnika: zdruzitev prvih dveh poti in razcep tretje.
    v = [('v', j) for j in range(1, 4)]
    nx.add_cycle(G, [u(1, k + 1), u(2, k + 1), v[0]])
    nx.add_cycle(G, [u(3, k + 1), v[1], v[2]])

    # Desni K2,3 in tri povezave do trikotnikov.
    for j in range(1, 4):
        z = ('z', j)
        G.add_edge(v[j - 1], z)
        for b in (('b', 1), ('b', 2)):
            G.add_edge(z, b)

    G = nx.convert_node_labels_to_integers(G, ordering='sorted', label_attribute='oznaka')
    if (len(G) != 16 + 4*k or not nx.is_connected(G)
            or nx.number_of_selfloops(G) or any(d != 3 for _, d in G.degree())):
        raise RuntimeError('Napacna konstrukcija H(k).')
    return G


def izris(rezultati, delte):
    import matplotlib.pyplot as plt
    mapa = MAPA / 'slike_rezultatov'
    mapa.mkdir(exist_ok=True)
    n = [r['n'] for r in rezultati]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(n, [r['delta'] for r in rezultati], 'o-', label='H(k)')
    ax.plot(n, [1]*len(n), '--', label='Trilobiti (teorija)')
    if delte:
        ns = sorted(delte)
        ax.plot(ns, [delte[x] for x in ns], 's:', label='Ohlajanje (najmanjša najdena Δ)')
    ax.scatter([12], [0], marker='D', label='Franklinov graf', zorder=5)
    ax.set(xlabel='Število vozlišč n', ylabel=r'$\Delta(G)$', title='Primerjava družin kubičnih grafov')
    ax.grid(alpha=.25)
    ax.legend()
    fig.tight_layout()
    for ext in ('png', 'svg'):
        fig.savefig(mapa / f'07_primerjava_H.{ext}', dpi=200)
    plt.close(fig)

    # Isti graf H(1), z dvema optimalnima mnozicama.
    G = graf_H(1)
    r = rezultati[0]
    pos = {}
    for node, a in G.nodes(data='oznaka'):
        t = a[0]
        if t == 'u':
            _, j, i = a
            pos[node] = (i, 3-j)
        elif t == 'm':
            pos[node] = (a[1]+.30, 1.5)
        elif t == 'a':
            pos[node] = (-1, 2.5-a[1])
        elif t == 'v':
            pos[node] = (3, {1:1.5, 2:.4, 3:-.5}[a[1]])
        elif t == 'z':
            pos[node] = (4, {1:1.5, 2:.4, 3:-.5}[a[1]])
        elif t == 'b':
            pos[node] = (5, 1.5-(a[1]-1)*1.7)
    fig, axes = plt.subplots(2, 1, figsize=(9, 6.4))
    for ax, key, title in zip(axes, ('S_c_ind', 'S_gamma'),
                             ('Največji inducirani 2-regularni podgraf', 'Najmanjša (1,2)-dominantna množica')):
        S = set(r[key])
        nx.draw_networkx_edges(G, pos, ax=ax, edge_color='0.75', width=1.2)
        nx.draw_networkx_edges(G, pos, ax=ax, edgelist=[(a,b) for a,b in G.edges if a in S and b in S], width=2.7, edge_color='tab:blue')
        nx.draw_networkx_nodes(G, pos, ax=ax, node_color=['tab:blue' if v in S else '0.85' for v in G], node_size=300, edgecolors='0.3')
        nx.draw_networkx_labels(G, pos, ax=ax, font_size=8, font_color='black')
        ax.set_title(f'{title} (|S| = {len(S)})', fontsize=11)
        ax.set_axis_off()
    fig.suptitle('H(1): 20 vozlišč, Δ = 2; obarvana vozlišča so izbrana')
    fig.tight_layout()
    for ext in ('png', 'svg'):
        fig.savefig(mapa / f'08_podgrafa_H1.{ext}', dpi=200)
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--highs', action='store_true', help='Uporabi referencni HiGHS.')
    p.add_argument('--max-n', type=int, default=60)
    args = p.parse_args()
    if args.max_n < 20:
        p.error('--max-n mora biti vsaj 20.')
    if args.highs:
        from funkcija_c_ind_networkx import c_ind
    else:
        from funkcija_c_ind import c_ind
    delte = najmanjse_delte()
    rezultati = []
    for k in range(1, (args.max_n-16)//4 + 1):
        G = graf_H(k)
        r = izracun(f'H({k})', G, c_ind)
        n = r['n']
        if (r['c_ind'], r['gamma_12']) != (n//2+2, n//2+3):
            raise RuntimeError(f'H({k}): odstopanje od teoretskih vrednosti.')
        r['k'] = k
        rezultati.append(r)
        print(f"H({k}): n={n}, c_ind={r['c_ind']}, gamma={r['gamma_12']}, delta={r['delta']}, delta ohlajanja={delte.get(n, '-')}", flush=True)
    with (MAPA / 'rezultati' / 'rezultati_novi_grafi.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rezultati[0]))
        w.writeheader()
        w.writerows(rezultati)
    izris(rezultati, delte)
    print(f'Vseh {len(rezultati)} grafov H(k) se ujema s teorijo.')
    print('Shranjeno: rezultati/rezultati_novi_grafi.csv in slike_rezultatov/07_primerjava_H.*, 08_podgrafa_H1.*')


if __name__ == '__main__':
    main()
