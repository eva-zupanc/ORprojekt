"""Eksperiment z vecjimi kubicnimi grafi.
python vecji_grafi.py --n 80 100 --poskusi 10 --cas 15
Vsak ILP ima svojo casovno omejitev. Nedokoncani izracuni niso optimumi.
"""
import argparse
import csv
import math
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from time import perf_counter

import networkx as nx
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import identity, vstack, csr_matrix
from trilobiti import trilobit
from novi_grafi import graf_H

MAPA = Path(__file__).resolve().parent.parent


def nakljucni_graf(n, seme):
    # Lokalni generator zagotavlja ponovljivost, tudi ce prvi graf ni povezan.
    import random
    rng = random.Random(seme)
    while True:
        G = nx.random_regular_graph(3, n, seed=rng)
        if nx.is_connected(G):
            return G


def preveri(G, S, gama):
    if not S <= set(G):
        return False
    if gama:
        return all(len(set(G.neighbors(v)) & S) >= 1 + (v in S) for v in G)
    return all(d == 2 for _, d in G.subgraph(S).degree())


def meje(G, S, meja, optimalno, gama):
    # Preverjena dopustna resitev je spodnja meja za maksimum in zgornja
    # za minimum. Ce je ni, imamo vedno prazno mnozico oziroma V(G).
    n = len(G)
    if S is None:
        S = set(G) if gama else set()
    if not preveri(G, S, gama):
        raise RuntimeError('Solver je vrnil nedopustno resitev.')
    if optimalno:
        return len(S), len(S), S
    # Osnovni teoreticni meji: gamma >= n/2; c_ind <= 3n/4
    # (vsak izbrani ima enega zunanjega soseda, zunanji pa najvec tri izbrane).
    if gama:
        spodnja = n // 2
        if meja is not None and math.isfinite(meja):
            spodnja = max(spodnja, math.ceil(meja - 1e-5))
        return min(spodnja, len(S)), len(S), S
    zgornja = 3*n // 4
    if meja is not None and math.isfinite(meja):
        zgornja = min(zgornja, math.floor(meja + 1e-5))
    return len(S), max(len(S), zgornja), S


def resi_highs(G, cas, gama):
    voz = list(G)
    n = len(voz)
    t = perf_counter()
    A = csr_matrix(nx.to_scipy_sparse_array(G, nodelist=voz, dtype=float))
    I = identity(n, format='csr')
    if gama:
        omejitve = LinearConstraint(A-I, 1, np.inf)
        cilj = np.ones(n)
    else:
        omejitve = LinearConstraint(vstack([A-2*I, A+I], format='csr'),
                    np.r_[np.zeros(n), np.full(n, -np.inf)],
                    np.r_[np.full(n, np.inf), np.full(n, 3.)])
        cilj = -np.ones(n)
    r = milp(c=cilj, integrality=np.ones(n), bounds=Bounds(0, 1),
             constraints=omejitve, options={'time_limit': cas, 'mip_rel_gap': 0.0})
    opt = r.status == 0 and r.x is not None
    if r.status not in (0, 1):
        raise RuntimeError(f'HiGHS: {r.message}')
    S = None if r.x is None else {v for v, x in zip(voz, r.x) if x > .5}
    meja = getattr(r, 'mip_dual_bound', None)
    if meja is not None and not gama:
        meja = -meja
    lo, hi, S = meje(G, S, meja, opt, gama)
    return lo, hi, S, 'optimal' if opt else 'limit', perf_counter()-t


def resi_scip(G, cas):
    # Enak model in nastavitve kot v funkcija_c_ind.py, z omejitvijo casa.
    from pyscipopt import Model, quicksum, SCIP_PARAMSETTING
    t = perf_counter()
    m = Model('c_ind_vecji')
    try:
        m.hideOutput()
        m.setSeparating(SCIP_PARAMSETTING.OFF)
        m.setRealParam('limits/gap', 0.)
        m.setRealParam('limits/absgap', 0.)
        m.setRealParam('limits/time', cas)
        x = {v: m.addVar(vtype='B') for v in G}
        for v in G:
            s = quicksum(x[u] for u in G.neighbors(v))
            m.addCons(s >= 2*x[v])
            m.addCons(s+x[v] <= 3)
        m.setObjective(quicksum(x.values()), 'maximize')
        m.optimize()
        status = str(m.getStatus())
        if status not in ('optimal', 'timelimit'):
            raise RuntimeError(f'SCIP: {status}')
        sol = m.getBestSol()
        S = None if sol is None else {v for v in G if m.getSolVal(sol, x[v]) > .5}
        lo, hi, S = meje(G, S, m.getDualbound(), status == 'optimal', False)
        return lo, hi, S, status, perf_counter()-t
    finally:
        m.freeProb()


def poskusi(ns, st):
    for n in sorted(set(ns)):
        yield 'trilobit', n, 0, trilobit(n)
        if n >= 20 and (n-16) % 4 == 0:
            yield 'H', n, 0, graf_H((n-16)//4)
        for i in range(1, st+1):
            seme = n*1000+i
            yield 'nakljucni', n, seme, nakljucni_graf(n, seme)


POLJA = ['druzina','n','seme','solver_c_ind','casovna_omejitev_s',
         'c_ind','c_spodnja','c_zgornja','status_c','cas_c_s',
         'gamma_12','gamma_spodnja','gamma_zgornja','status_gamma','cas_gamma_s',
         'delta','delta_spodnja','delta_zgornja','c_ind_deljeno_n','gamma_minus_c_ind',
         'razlika_spodnja','razlika_zgornja','S_c_ind','S_gamma','graph6']


def izracun(druzina, n, seme, G, cas, highs):
    assert len(G) == n and nx.is_connected(G) and nx.number_of_selfloops(G) == 0
    assert all(d == 3 for _, d in G.degree())
    c0,c1,S,sc,tc = resi_highs(G,cas,False) if highs else resi_scip(G,cas)
    g0,g1,D,sg,tg = resi_highs(G,cas,True)
    c = c0 if c0 == c1 else None
    g = g0 if g0 == g1 else None
    if druzina != 'nakljucni':
        pric_c = n//2 + (1 if druzina == 'trilobit' else 2)
        pric_g = pric_c+1
        if not (c0 <= pric_c <= c1 and g0 <= pric_g <= g1):
            raise RuntimeError('Meje se ne ujemajo s teorijo.')
    return dict(druzina=druzina,n=n,seme=seme,solver_c_ind='HiGHS' if highs else 'SCIP_OFF',
        casovna_omejitev_s=cas,c_ind=c,c_spodnja=c0,c_zgornja=c1,status_c=sc,cas_c_s=round(tc,6),
        gamma_12=g,gamma_spodnja=g0,gamma_zgornja=g1,status_gamma=sg,cas_gamma_s=round(tg,6),
        delta=None if c is None else c-n//2,delta_spodnja=c0-n//2,delta_zgornja=c1-n//2,
        c_ind_deljeno_n=None if c is None else c/n,
        gamma_minus_c_ind=None if c is None or g is None else g-c,
        razlika_spodnja=g0-c1,razlika_zgornja=g1-c0,
        S_c_ind=sorted(S),S_gamma=sorted(D),graph6=nx.to_graph6_bytes(G,header=False).decode().strip())


def izrisi(vrstice, mapa):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    mapa.mkdir(parents=True,exist_ok=True)
    nak = [r for r in vrstice if r['druzina']=='nakljucni']
    ns = sorted({int(r['n']) for r in vrstice})
    def shrani(fig, ime):
        fig.tight_layout()
        for ext in ('png','svg'):
            fig.savefig(mapa/f'{ime}.{ext}', dpi=180)
        plt.close(fig)
    # Navpicne crte so intervali optimuma, ne napake merjenja.
    for ime, ylabel, lo, hi, faktor, teorija in [
        ('09_vecji_delta',r'$\Delta(G)$','delta_spodnja','delta_zgornja',False,True),
        ('10_vecji_delezi',r'$c_{\mathrm{ind}}(G)/n$','c_spodnja','c_zgornja',True,False),
        ('11_vecji_razlika',r'$\gamma_{1,2}(G)-c_{\mathrm{ind}}(G)$','razlika_spodnja','razlika_zgornja',False,False)]:
        fig, ax = plt.subplots(figsize=(8,4.7))
        for i,(d,label,marker) in enumerate([('nakljucni','Naključni grafi','o'),('trilobit','Trilobiti','s'),('H','H(k)','^')]):
            rows=[r for r in vrstice if r['druzina']==d]
            exact=[r for r in rows if int(r[lo])==int(r[hi])]
            partial=[r for r in rows if int(r[lo])!=int(r[hi])]
            def y(r,key): return int(r[key])/(int(r['n']) if faktor else 1)
            ax.scatter([int(r['n']) for r in exact],[y(r,lo) for r in exact],marker=marker,label=label,color=f'C{i}',alpha=.8)
            for j,r in enumerate(partial):
                x=int(r['n']); a,b=y(r,lo),y(r,hi)
                ax.plot([x,x],[a,b],color=f'C{i}',alpha=.4,marker='_',label=f'{label}: interval' if j==0 else None)
        if teorija:
            ax.plot(ns,[1]*len(ns),'--',color='C1',alpha=.6,label='Trilobiti: teorija')
            ax.plot(ns,[2]*len(ns),'--',color='C2',alpha=.6,label='H(k): teorija')
        ax.set(xlabel='Število vozlišč n',ylabel=ylabel)
        ax.grid(alpha=.25); ax.legend(fontsize=8)
        shrani(fig,ime)
    fig,ax=plt.subplots(figsize=(8,4.7))
    for d,label,marker in [('nakljucni','Naključni','o'),('trilobit','Trilobiti','s'),('H','H(k)','^')]:
        rows=[r for r in vrstice if r['druzina']==d]
        for key,st,p in [('cas_c_s','status_c','c_ind'),('cas_gamma_s','status_gamma','gamma')]:
            ax.scatter([int(r['n']) for r in rows],[float(r[key]) for r in rows],marker=marker,
                       facecolors='none' if p=='gamma' else None,label=f'{label}: {p}',alpha=.7)
    ax.set(xlabel='Število vozlišč n',ylabel='Čas izračuna (s)',yscale='log')
    ax.grid(alpha=.25); ax.legend(fontsize=8)
    shrani(fig,'12_vecji_casi')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--n',type=int,nargs='+',default=[80,100])
    p.add_argument('--poskusi',type=int,default=10)
    p.add_argument('--cas',type=float,default=15.,help='Sekunde na posamezen ILP')
    p.add_argument('--highs',action='store_true',help='Uporabi HiGHS tudi za c_ind')
    p.add_argument('--izhod',type=Path,default=MAPA/'rezultati'/'rezultati_vecji_grafi.csv')
    p.add_argument('--slike',type=Path,default=MAPA/'slike_rezultatov')
    args=p.parse_args()
    if any(n<10 or n%2 for n in args.n) or args.poskusi<0 or args.cas<=0 or not math.isfinite(args.cas):
        p.error('n mora biti sodo in >= 10, poskusi >= 0, cas > 0.')
    if not args.highs:
        import pyscipopt  # preveri namestitev, preden zacnemo
    args.izhod.parent.mkdir(parents=True,exist_ok=True)
    obstaja=args.izhod.exists() and args.izhod.stat().st_size>0
    rows=[]
    if obstaja:
        with args.izhod.open(newline='',encoding='utf-8-sig') as f:
            rd=csv.DictReader(f)
            if rd.fieldnames!=POLJA: raise RuntimeError('Nezdruzljiv obstojeci CSV.')
            rows=list(rd)
        # Ne mesamo razlicnih solverjev ali casovnih omejitev v istih grafikonih.
        if any(r['solver_c_ind']!=('HiGHS' if args.highs else 'SCIP_OFF') or float(r['casovna_omejitev_s'])!=args.cas for r in rows):
            p.error('Za drugo nastavitev uporabi nov --izhod in po moznosti --slike.')
    done={(r['druzina'],int(r['n']),int(r['seme'])) for r in rows}
    with args.izhod.open('a',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=POLJA)
        if not obstaja: w.writeheader(); f.flush()
        for d,n,s,G in poskusi(args.n,args.poskusi):
            if (d,n,s) in done: continue
            print(f'{d}, n={n}, seme={s}: ',end='',flush=True)
            r=izracun(d,n,s,G,args.cas,args.highs)
            w.writerow(r); f.flush()
            rows.append(r); done.add((d,n,s))
            print(f"c_ind=[{r['c_spodnja']},{r['c_zgornja']}], gamma=[{r['gamma_spodnja']},{r['gamma_zgornja']}], "
                  f"delta=[{r['delta_spodnja']},{r['delta_zgornja']}], "
                  f"cas={r['cas_c_s']+r['cas_gamma_s']:.2f}s",flush=True)
    izrisi(rows,args.slike)
    exact=sum(r['c_ind'] not in (None,'') and r['gamma_12'] not in (None,'') for r in rows)
    print(f'Grafov z obema dokazano dolocenima vrednostma: {exact}/{len(rows)}')
    print(f'Rezultati: {args.izhod}; slike: {args.slike}')

if __name__=='__main__':
    main()
