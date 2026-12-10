"""Izris rezultatov projekta iz lokalnih CSV datotek. Zagon: python izris_rezultatov.py"""
import ast
import csv
from collections import defaultdict
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from statistics import median

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import networkx as nx

MAPA = Path(__file__).resolve().parent.parent
IZHOD = MAPA / 'slike_rezultatov'


def preberi(ime):
    with (MAPA / ime).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def shrani(fig, ime):
    fig.tight_layout()
    fig.savefig(IZHOD / (ime + '.png'), dpi=220, bbox_inches='tight')
    fig.savefig(IZHOD / (ime + '.svg'), bbox_inches='tight')
    plt.close(fig)
    print(f'Shranjeno: slike_rezultatov/{ime}.png in .svg')


def main():
    IZHOD.mkdir(exist_ok=True)
    g = preberi('rezultati/rezultati_gamma.csv')
    if not g:
        raise ValueError('Ni rezultatov gama.')
    skupine = defaultdict(list)
    for r in g:
        skupine[int(r['n'])].append(r)
    ns = sorted(skupine)
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    for n in ns:
        rs = skupine[n]
        for k, oznaka, barva, marker, zamik in [('c_ind', r'$c_{ind}$', '#335b91', 'o', -.22), ('gamma_12', r'$\gamma_{1,2}$', '#b65d31', '^', .22)]:
            ax.scatter([n+zamik]*len(rs), [int(r[k]) for r in rs], label=oznaka if n==ns[0] else None, color=barva, marker=marker, alpha=.65)
    ax.plot(ns, [n/2 for n in ns], '--', color='.45', label=r'$n/2$')
    ax.set(xlabel='Število vozlišč n', ylabel='Vrednost parametra', title='Primerjava parametrov na grafih simuliranega ohlajanja', xticks=ns)
    ax.grid(alpha=.2); ax.legend()
    shrani(fig, '01_primerjava_gamma')

    fig, ax = plt.subplots(figsize=(7.5, 4.3))
    ax.plot(ns, [min(int(r['delta']) for r in skupine[n]) for n in ns], 'o-', label='Najmanjša najdena Δ')
    ax.axhline(0, color='.45', linestyle='--', label='Meja domneve')
    ax.set(xlabel='Število vozlišč n', ylabel='Δ = c_ind − n/2', title='Najmanjša najdena Δ po velikostih grafov', xticks=ns)
    ax.grid(alpha=.2); ax.legend()
    shrani(fig, '02_najmanjsa_delta')

    # Izris konkretnega grafa, ki ima najmanjso delto in med njimi najvecjo razliko.
    r = min(g, key=lambda r: (int(r['delta']), int(r['gamma_minus_c_ind']), int(r['n']), int(r['graf'])))
    G = nx.from_graph6_bytes(r['graph6'].strip().encode('ascii'))
    Sg = set(ast.literal_eval(r['S_gamma']))
    # Ponovni izracun c_ind, da so oznake vozlisc skladne z graph6.
    from funkcija_c_ind_networkx import c_ind
    c, Sc = c_ind(G)
    if c != int(r['c_ind']) or len(Sg) != int(r['gamma_12']) or not all(len(set(G.neighbors(v)) & Sg) >= (2 if v in Sg else 1) for v in G):
        raise ValueError('Neskladna mnozica za izris.')
    pos = nx.kamada_kawai_layout(G)
    fig, axes = plt.subplots(1, 2, figsize=(10, 5))
    for ax, S, title in zip(axes, [Sc,Sg], [f'Največji inducirani 2-regularni podgraf (|S|={c})', f'Najmanjša (1,2)-dominantna množica (|S|={len(Sg)})']):
        nx.draw_networkx_edges(G, pos, ax=ax, edge_color='#b4bcc4', width=1.0)
        nx.draw_networkx_edges(G, pos, ax=ax, edgelist=list(G.subgraph(S).edges()), edge_color='#276777', width=2.2)
        nx.draw_networkx_nodes(G, pos, ax=ax, nodelist=list(G), node_color=['#276777' if v in S else '#e5e7eb' for v in G], edgecolors='#64748b', node_size=260)
        nx.draw_networkx_labels(G, pos, ax=ax, labels={v:str(v) for v in S}, font_color='white', font_size=8)
        nx.draw_networkx_labels(G, pos, ax=ax, labels={v:str(v) for v in G if v not in S}, font_color='#253344', font_size=8)
        ax.set_title(title, fontsize=10); ax.set_axis_off()
    fig.suptitle(f'Isti kubični graf: n={r["n"]}, seme={r["seme"]}, Δ={r["delta"]}\nObarvana vozlišča pripadajo izbrani množici S', fontsize=12)
    shrani(fig, '03_primer_podgrafov')

    if (MAPA/'Testne datoteke'/'rezultati_solverjev.csv').exists():
        rs = preberi('Testne datoteke/rezultati_solverjev.csv')
        rs = [r for r in rs if r.get('cas_scip_s') and r.get('cas_highs_s')]
        if rs:
            fig, ax = plt.subplots(figsize=(6.5,4))
            ax.bar(['HiGHS','SCIP'], [sum(float(r[k]) for r in rs) for k in ['cas_highs_s','cas_scip_s']], color=['#335b91','#b65d31'])
            ax.set(ylabel='Skupni čas (s)', title=f'Primerjava solverjev na {len(rs)} grafih'); ax.grid(axis='y',alpha=.2)
            shrani(fig, '04_primerjava_solverjev')
    if (MAPA/'Testne datoteke'/'rezultati_nastavitev_scip.csv').exists():
        rs = preberi('Testne datoteke/rezultati_nastavitev_scip.csv')
        casi = defaultdict(list)
        for r in rs:
            casi[(r['nastavitev'],r['graf'])].append(float(r['cas_s']))
        total = defaultdict(float)
        for (s,_), t in casi.items():
            total[s] += median(t)
        if total:
            imena = sorted(total, key=total.get)
            fig, ax = plt.subplots(figsize=(7,4))
            ax.barh(imena, [total[s] for s in imena]); ax.invert_yaxis()
            ax.set(xlabel='Vsota median časov po grafih (s)', title='Primerjava nastavitev SCIP'); ax.grid(axis='x',alpha=.2)
            shrani(fig, '05_nastavitve_scip')


if __name__ == '__main__':
    main()
