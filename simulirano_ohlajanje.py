import networkx as nx
import random
import math
import time

from funkcija_c_ind_networkx import c_ind


# --- Pomozne funkcije za grafe ---

def nakljucni_kubicen_graf(n):
    """Generira nakljucen povezan kubicen graf z n vozlisci."""
    if n % 2 != 0 or n < 4:
        # sodost n izhaja iz leme o rokovanju (3 * n mora biti sodo)
        raise ValueError("n mora biti sodo in vsaj 4.")
    while True:
        G = nx.random_regular_graph(3, n)
        if nx.is_connected(G):
            return G


def kljuc_grafa(G):
    """Ceneni (oznaceni) kljuc grafa za predpomnilnik: mnozica urejenih povezav."""
    return frozenset((u, v) if u < v else (v, u) for u, v in G.edges())


def prestej_kratke_cikle(G, max_dolzina=5):
    """
    Prestej inducirane cikle dolzin 3..max_dolzina.
    Lastna DFS enumeracija: vsak cikel se steje z najmanjsim vozliscem kot
    zacetkom, v dveh smereh (zato na koncu delimo z 2). V kubicnem grafu je
    vejanje najvec 2, zato je to zelo hitro.
    """
    adj = {v: set(G.neighbors(v)) for v in G.nodes()}
    stevec = 0

    for start in adj:
        pot = [start]
        v_poti = {start}

        def dfs(zadnji):
            nonlocal stevec
            for w in adj[zadnji]:
                if w == start:
                    d = len(pot)
                    if d >= 3 and d >= 3:
                        # cikel pot[0..d-1]; preveri, da ni tetiv
                        # (stevilo povezav znotraj vozlisc == d)
                        st = 0
                        for a in pot:
                            st += len(adj[a] & v_poti)
                        if st == 2 * d:
                            stevec += 1
                    continue
                if w < start or w in v_poti or len(pot) >= max_dolzina:
                    continue
                pot.append(w)
                v_poti.add(w)
                dfs(w)
                pot.pop()
                v_poti.remove(w)

        dfs(start)

    return stevec // 2


# --- Preklop povezav (na mestu, z razveljavitvijo) ---

def preklop_povezav(G, poskusi=100):
    """
    Izvede 2-switch NA MESTU na G. Vrne (u, v, x, y), kjer sta bili povezavi
    (u,v), (x,y) zamenjani z (u,x), (v,y); ali None, ce preklop ni mogoc.
    Graf ostane enostaven, kubicen in povezan.
    """
    edges = list(G.edges())
    if len(edges) < 2:
        return None

    for _ in range(poskusi):
        e1, e2 = random.sample(edges, 2)
        u, v = e1 if random.random() < 0.5 else (e1[1], e1[0])
        x, y = e2 if random.random() < 0.5 else (e2[1], e2[0])

        if len({u, v, x, y}) < 4:
            continue
        if G.has_edge(u, x) or G.has_edge(v, y):
            continue

        G.remove_edge(u, v)
        G.remove_edge(x, y)
        G.add_edge(u, x)
        G.add_edge(v, y)

        if nx.is_connected(G):
            return (u, v, x, y)

        razveljavi_preklop(G, (u, v, x, y))

    return None


def razveljavi_preklop(G, preklop):
    u, v, x, y = preklop
    G.remove_edge(u, x)
    G.remove_edge(v, y)
    G.add_edge(u, v)
    G.add_edge(x, y)


# --- Ocena grafa s predpomnilnikom ---

def oceni(G, n, beta, predpomnilnik, statistika):
    """Vrne (f, delta, (c_ind, S), st_ciklov). Rezultati so predpomnjeni po grafu."""
    k = kljuc_grafa(G)
    if k in predpomnilnik:
        statistika['zadetki'] += 1
        cind_S, cikli = predpomnilnik[k]
    else:
        t0 = time.time()
        cind_S = c_ind(G)          # par (c_ind, S)
        statistika['cas_cind'] += time.time() - t0
        statistika['st_cind'] += 1
        cikli = prestej_kratke_cikle(G, 5) if beta > 0 else 0
        predpomnilnik[k] = (cind_S, cikli)

    delta = cind_S[0] - n / 2
    return delta + beta * cikli, delta, cind_S, cikli


# --- Glavna funkcija simuliranega ohlajanja ---

def simulirano_ohlajanje(n, T0=1.0, T_min=0.15, alpha=0.995, L=50,
                         seme=None, beta=0.05):
    """
    Simulirano ohlajanje po kubicnih grafih z n vozlisci.
    Cena: f = (c_ind - n/2) + beta * (st. kratkih induciranih ciklov).
    Najboljsi graf se izbere leksikografsko: najprej najmanjsa delta,
    nato najmanj ciklov.
    """
    if seme is not None:
        random.seed(seme)

    statistika = {'st_cind': 0, 'cas_cind': 0.0, 'zadetki': 0}
    predpomnilnik = {}

    x = nakljucni_kubicen_graf(n)
    f_x, delta_x, cind_x, cikli_x = oceni(x, n, beta, predpomnilnik, statistika)

    x_best = x.copy()
    best = (delta_x, cikli_x, cind_x)   # cind_x je par (c_ind, S)

    T = T0
    while T > T_min:
        for _ in range(L):
            preklop = preklop_povezav(x)
            if preklop is None:
                continue

            f_y, delta_y, cind_y, cikli_y = oceni(x, n, beta, predpomnilnik, statistika)
            delta_f = f_y - f_x

            if delta_f <= 0 or random.random() < math.exp(-delta_f / T):
                f_x, delta_x, cind_x, cikli_x = f_y, delta_y, cind_y, cikli_y
                if (delta_x, cikli_x) < best[:2]:
                    x_best = x.copy()
                    best = (delta_x, cikli_x, cind_x)
            else:
                razveljavi_preklop(x, preklop)
        T *= alpha

    return {
        'n': n,
        'T0': T0,
        'T_min': T_min,
        'alpha': alpha,
        'L': L,
        'seme': seme,
        'st_kratkih_ind_ciklov': best[1],
        'c_ind': (best[2][0], sorted(best[2][1])),
        'delta': best[0],
        'graph6': nx.to_graph6_bytes(x_best, header=False).decode('ascii').strip(),
    }