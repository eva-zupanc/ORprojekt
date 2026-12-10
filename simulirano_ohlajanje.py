import networkx as nx
import random
import math

from funkcija_c_ind import c_ind


# --- Pomozne funkcije za grafe ---

def nakljucni_kubicen_graf(n):
    """Generira naključen povezan kubičen graf z n vozlišči."""
    if n % 2 != 0 or n < 4:
        raise ValueError("n mora biti sodo in vsaj 4.")     # kubični grafi so po lemi o rokovanju sode stopnje
    while True:
        G = nx.random_regular_graph(3, n)                   # zgenerira naključen 3-regularen graf
        if nx.is_connected(G):                              # ponavljamo, dokler ne dobimo povezanega grafa
            return G


def kljuc_grafa(G):
    """
    Ključ grafa za predpomnilnik: množica urejenih parov 
    vozlišč (tj. množica povezav).
    """
    return frozenset((u, v) if u < v else (v, u) for u, v in G.edges())


def prestej_kratke_cikle(G, max_dolzina=5):
    """
    Prestej inducirane cikle dolzin 3, 4, ..., max_dolzina.

    Postopek: iz vsakega vozlišča `start` z iskanjem v globino (DFS) gradimo
    poti. Cikel zaznamo, ko se pot vrne v `start`. Da vsak cikel preštejemo
    samo z enim začetnim vozliščem, dovolimo le vozlišča večja od `start`
    (start je torej najmanjše vozlišče cikla). Vsak cikel pa še vedno najdemo
    v obeh smereh obhoda, zato na koncu delimo z 2.
    Pri kubičnem grafu ima vsako vozlišče 3 sosede, zato je vejanje majhno
    in je štetje zelo poceni v primerjavi z MILP.
    """
    adj = {v: set(G.neighbors(v)) for v in G.nodes()}                   # množice sosedov vseh vozlišč grafa
    stevec = 0

    for start in adj:
        pot = [start]
        v_poti = {start}

        def dfs(zadnji):
            nonlocal stevec
            for w in adj[zadnji]:
                if w == start:                                          # pot se je vrnila v začetek --> imamo cikel z d vozlišči
                    d = len(pot)
                    if d >= 3:                                          # d=2 je le pot naprej-nazaj
                        # Test induciranosti: za vsako vozlišče cikla
                        # preštejemo sosede, ki so tudi v ciklu. Brez tetiv
                        # ima vsako vozlišče natanko 2 taka soseda, skupaj 2*d.
                        # Če je vsota večja, obstaja tetiva.
                        st = 0
                        for a in pot:
                            st += len(adj[a] & v_poti)
                        if st == 2 * d:
                            stevec += 1
                    continue

                # Preskoči: manjše vozlišče od start (cikel bi štel drugi
                # start), vozlišče, ki je že v poti (ne bi bil cikel),
                # ali pot, ki je že dosegla največjo dolžino.
                if w < start or w in v_poti or len(pot) >= max_dolzina:
                    continue

                # Podaljšaj pot, rekurzivno nadaljuj, nato razveljavi.
                pot.append(w)
                v_poti.add(w)
                dfs(w)
                pot.pop()
                v_poti.remove(w)

        dfs(start)

    return stevec // 2                                                  # Vsak cikel je bil najden dvakrat (obe smeri obhoda).


# --- Preklop povezav (narejen na mestu, z možnostjo razveljavitve) ---

def preklop_povezav(G, poskusi=100):
    """
    Izvede 2-switch NA MESTU na grafu G (graf se spremeni). 
    Izbereta se dve povezavi (u,v) in (x,y); nadomestita ju (u,x) in (v,y).
    Vsa štiri vozlišča ohranijo stopnjo 3, torej graf ostane kubičen.
    Vrne (u, v, x, y), da lahko preklop kasneje razveljavimo, ali None, 
    če v "poskusi" poskusih ni našel veljavnega preklopa (zahtevamo namreč,
    da graf ostane enostaven, kubicen in povezan).
    """
    edges = list(G.edges())
    if len(edges) < 2:
        return None

    for _ in range(poskusi):
        e1, e2 = random.sample(edges, 2)                            # naključni različni povezavi
        # Naključno obrnemo smer vsake povezave, sicer bi (u,x),(v,y) vedno
        # nastali iz iste kombinacije krajišč (pristranskost). Tako sta
        # mogoči obe izbiri novih povezav.
        u, v = e1 if random.random() < 0.5 else (e1[1], e1[0])
        x, y = e2 if random.random() < 0.5 else (e2[1], e2[0])

        if len({u, v, x, y}) < 4:                                   # Povezavi se ne smeta dotikati (skupno vozlišče).
            continue
        if G.has_edge(u, x) or G.has_edge(v, y):                    # Novi povezavi ne smeta že obstajati (sicer dobimo multigraf).
            continue
        
        # Izvedemo preklop direktno na G:
        G.remove_edge(u, v)
        G.remove_edge(x, y)
        G.add_edge(u, x)
        G.add_edge(v, y)

        if nx.is_connected(G):
            return (u, v, x, y)

        razveljavi_preklop(G, (u, v, x, y))                         # Če dobljeni graf ni povezan, preklop razveljavimo. 

    return None


def razveljavi_preklop(G, preklop):
    """Povrne graf v stanje pred preklopom (u,v,x,y): (u,x),(v,y) -> (u,v),(x,y)."""
    u, v, x, y = preklop
    G.remove_edge(u, x)
    G.remove_edge(v, y)
    G.add_edge(u, v)
    G.add_edge(x, y)


# --- Ocena grafa s predpomnilnikom ---

def oceni(G, n, beta, predpomnilnik):
    """
    Vrne (f, delta, (c_ind, S), st_ciklov) za graf G.

      f          = delta + beta * st_ciklov   -> uporablja se v Metropolisu
      delta      = c_ind - n/2               
      (c_ind, S) = rezultat ILP (velikost in množica) <- dobimo iz datoteke funkcija_c_ind
      st_ciklov  = število induciranih ciklov dolžine 3 do 5

    Najdražji del je ILP, zato rezultat za vsak že videni graf (po ključu
    povezav) shranimo v `predpomnilnik` in ga ne računamo ponovno.
    """
    k = kljuc_grafa(G)
    if k in predpomnilnik:
        cind_S, cikli = predpomnilnik[k]                # Zadetek: graf smo že ocenili, c_ind ni potreben.
    else:
        cind_S = c_ind(G)                               # Zgrešitev: izračunaj c_ind (klic zunanje funkcije z ILP, ki vrne par (c_ind, S)).
        cikli = prestej_kratke_cikle(G, 5) if beta > 0 else 0       # Cikle štejemo samo, če jih cena uporablja.
        predpomnilnik[k] = (cind_S, cikli)                          # Shranimo v predpomnilnik za naslednjič.

    delta = cind_S[0] - n / 2
    return delta + beta * cikli, delta, cind_S, cikli               # funkcija vrne (f, delta, (c_ind, S), st_ciklov)


# --- Glavna funkcija simuliranega ohlajanja ---

def simulirano_ohlajanje(n, T0=1.0, T_min=0.15, alpha=0.995, L=50,
                         seme=None, beta=0.05):
    """
    Simulirano ohlajanje po kubičnih grafih z n vozlišči.

    Parametri:
      n      število vozlišč (sodo, >= 4)
      T0     začetna temperatura (visoka: sprejmemo tudi veliko slabših korakov)
      T_min  končna temperatura (ko T pade pod to vrednost, iskanje se konča)
      alpha  faktor ohlajanja: po vsaki temperaturni stopnji T *= alpha
      L      število korakov (poskusov preklopa) pri isti temperaturi
      seme   seme generatorja naključnih števil (ponovljivost)
      beta   utež sekundarnega kriterija (število kratkih induciranih ciklov)

    Cena: f = (c_ind - n/2) + beta * (št. kratkih induciranih ciklov).
    Najboljši graf se izbere leksikografsko: najprej najmanjša delta,
    pri enaki delti najmanj ciklov.

    Skupno število korakov je približno L * ln(T_min/T0) / ln(alpha).
    """
    if seme is not None:
        random.seed(seme)

    predpomnilnik = {}                          # predpomnilnik ocen (glej funkcijo oceni())

    # Začetno stanje: naključen povezan kubični graf in njegova ocena
    x = nakljucni_kubicen_graf(n)
    f_x, delta_x, cind_x, cikli_x = oceni(x, n, beta, predpomnilnik)

    # Najboljši rezultat do sedaj: shranimo kopijo grafa x (ker se ta v nadaljevanju spreminja na mestu) in trojico ocen
    x_best = x.copy()
    best = (delta_x, cikli_x, cind_x)   # cind_x je par (c_ind, S)

    # Osrednji del ohlajanja:
    T = T0
    while T > T_min:
        for _ in range(L):                      # L poskusov pri isti temperaturi
            preklop = preklop_povezav(x)
            if preklop is None:
                continue

            # Ocenimo novi graf (po potrebi z ILP, sicer iz predpomnilnika):
            f_y, delta_y, cind_y, cikli_y = oceni(x, n, beta, predpomnilnik)

            # Sprememba cene: negativna = izboljšanje, pozitivna = poslabšanje.
            delta_f = f_y - f_x

            # Metropolisov kriterij:
            #    - izboljšanje ali enaka cena: vedno sprejmemo;
            #    - poslabšanje: sprejmemo z verjetnostjo exp(-delta_f / T).
            #      Pri visoki T so slabši koraki pogosto sprejeti (exploration),
            #      pri nizki T redko (exploitation).
            if delta_f <= 0 or random.random() < math.exp(-delta_f / T):        # Sprejeto: x je že spremenjen, zapomnimo si njegovo oceno.
                f_x, delta_x, cind_x, cikli_x = f_y, delta_y, cind_y, cikli_y

                # Graf lahko sprejmemo, četudi ni najboljši. Še vedno pa si zapomnimo, kateri je bil najboljši doslej (in to posodobimo le v primeru, da je sprejeti graf res boljši).
                if (delta_x, cikli_x) < best[:2]:
                    x_best = x.copy()
                    best = (delta_x, cikli_x, cind_x)
            else:                                                               # Zavrnjeno: preklop razveljavimo.
                razveljavi_preklop(x, preklop)
        
        T *= alpha  # znižamo temperaturo ohlajanja (ta se niža geometrijsko)

    return {
        'n': n,
        'T0': T0,
        'T_min': T_min,
        'alpha': alpha,
        'L': L,
        'seme': seme,
        'st_kratkih_ind_ciklov': best[1],
        'c_ind': (best[2][0], sorted(best[2][1])),      # par (c_ind, S) najboljšega grafa; S se nanaša na oznake vozlišč v tem grafu
        'delta': best[0],       
        'graph6': nx.to_graph6_bytes(x_best, header=False).decode('ascii').strip()      # zapis najboljšega grafa
    }