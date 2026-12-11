from pathlib import Path
from itertools import combinations
import networkx as nx
import matplotlib.pyplot as plt

MAPA = Path(__file__).resolve().parent.parent
SLIKE = MAPA / "slike_rezultatov"
SLIKE.mkdir(exist_ok=True)

# --------------------------------------------------
# 1. Osnovni grafi in rocno izbrane mnozice
# --------------------------------------------------

grafi = [
    (
        "Polni graf $K_4$",
        nx.complete_graph(4),
        {0, 1, 2},          # za c_ind
        {0, 1, 2}           # za gamma
    ),
    (
        "Polni dvodelni graf $K_{3,3}$",
        nx.complete_bipartite_graph(3, 3),
        {0, 1, 3, 4},
        {0, 1, 3, 4}
    ),
    (
        "Trikotna prizma",
        nx.circular_ladder_graph(3),
        {0, 1, 3, 4},
        {0, 1, 2}
    ),
    (
        "Petersenov graf",
        nx.petersen_graph(),
        {0, 1, 3, 4, 6, 8},
        {0, 1, 2, 3, 4}
    ),
    (
        "Franklinov graf",
        nx.LCF_graph(12, [5, -5], 6),
        {0, 1, 2, 3, 4, 5},
        {0, 1, 2, 3, 4, 5}
    )
]

# --------------------------------------------------
# 2. Preverjanje pogojev
# --------------------------------------------------

def je_2_regularen_na_mnozici(G, S):
    return all(len(set(G.neighbors(v)) & S) == 2 for v in S)

def je_12_dominantna(G, D):
    return all(
        len(set(G.neighbors(v)) & D) >= (2 if v in D else 1)
        for v in G.nodes()
    )

# --------------------------------------------------
# 3. Neodvisno preverjanje optimalnosti
#    (brez uporabe vajinih funkcij)
# --------------------------------------------------

def optimalni_c_ind(G):
    najboljsi = 0
    n = G.number_of_nodes()

    vozlisca = list(G.nodes())
    for k in range(n + 1):
        for comb in combinations(vozlisca, k):
            S = set(comb)
            if je_2_regularen_na_mnozici(G, S):
                najboljsi = max(najboljsi, k)

    return najboljsi

def optimalna_gamma(G):
    najboljsi = G.number_of_nodes()
    n = G.number_of_nodes()

    vozlisca = list(G.nodes())
    for k in range(n + 1):
        for comb in combinations(vozlisca, k):
            D = set(comb)
            if je_12_dominantna(G, D):
                return k   # ker gremo od manjsih navzgor, je prvi optimum
    return najboljsi

# --------------------------------------------------
# 4. Preverjanje vnaprej izbranih mnozic
# --------------------------------------------------

for ime, G, S, D in grafi:
    assert je_2_regularen_na_mnozici(G, S), f"{ime}: mnozica za c_ind ni veljavna."
    assert je_12_dominantna(G, D), f"{ime}: mnozica za gamma ni veljavna."

    c_opt = optimalni_c_ind(G)
    g_opt = optimalna_gamma(G)

    assert len(S) == c_opt, f"{ime}: izbrana mnozica za c_ind ni optimalna."
    assert len(D) == g_opt, f"{ime}: izbrana mnozica za gamma ni optimalna."

    print(f"{ime}: c_ind = {c_opt}, gamma = {g_opt} -- preverjeno")

# --------------------------------------------------
# 5. Postavitve grafov
# --------------------------------------------------

def krozna_postavitev(vozlisca, scale=1.0):
    return nx.circular_layout(vozlisca, scale=scale)

postavitve = [
    # K4
    {
        0: (-0.8, 0.8),
        1: (0.8, 0.8),
        2: (0.8, -0.8),
        3: (-0.8, -0.8)
    },

    # K3,3
    {
        0: (-1, 1),
        1: (-1, 0),
        2: (-1, -1),
        3: (1, 1),
        4: (1, 0),
        5: (1, -1)
    },

    # Trikotna prizma
    {
        0: (-0.9, 0.6),
        1: (-0.9, -0.6),
        2: (0.0, 0.0),
        3: (0.9, 0.6),
        4: (0.9, -0.6),
        5: (0.0, -1.1)
    },

    # Petersen
    {
        **krozna_postavitev(range(5), scale=1.0),
        **krozna_postavitev(range(5, 10), scale=0.45)
    },

    # Franklin
    nx.circular_layout(range(12), scale=1.0)
]

# --------------------------------------------------
# 6. Risanje
# --------------------------------------------------

def narisi(parameter, barva, ime_datoteke):
    fig = plt.figure(figsize=(10.5, 6.8))
    gs = fig.add_gridspec(2, 6, hspace=0.4, wspace=0.35)

    mesta = [
        (0, 0), (0, 2), (0, 4),
        (1, 1), (1, 3)
    ]

    for (ime, G, S, D), pos, (i, j) in zip(grafi, postavitve, mesta):
        ax = fig.add_subplot(gs[i, j:j+2])

        T = S if parameter == "cind" else D

        izbrane_povezave = [(u, v) for u, v in G.edges() if u in T and v in T]
        ostale_povezave = [(u, v) for u, v in G.edges() if (u, v) not in izbrane_povezave]

        nx.draw_networkx_edges(
            G, pos,
            edgelist=ostale_povezave,
            edge_color="#B8BFC8",
            width=1.3,
            ax=ax
        )

        nx.draw_networkx_edges(
            G, pos,
            edgelist=izbrane_povezave,
            edge_color=barva,
            width=2.8,
            ax=ax
        )

        nx.draw_networkx_nodes(
            G, pos,
            nodelist=sorted(set(G.nodes()) - T),
            node_color="#E7EAEE",
            edgecolors="#7D8691",
            node_size=370,
            ax=ax
        )

        nx.draw_networkx_nodes(
            G, pos,
            nodelist=sorted(T),
            node_color=barva,
            edgecolors=barva,
            node_size=370,
            ax=ax
        )

        nx.draw_networkx_labels(
            G, pos,
            labels={v: str(v) for v in G.nodes()},
            font_size=9,
            font_color="white",
            ax=ax
        )

        # da bodo oznake na sivih vozliscih crne
        nx.draw_networkx_labels(
            G, pos,
            labels={v: str(v) for v in set(G.nodes()) - T},
            font_size=9,
            font_color="black",
            ax=ax
        )

        if parameter == "cind":
            podnapis = rf"$c_{{\mathrm{{ind}}}}(G) = {len(T)}$"
        else:
            podnapis = rf"$\gamma_{{1,2}}(G) = {len(T)}$"

        ax.set_title(f"{ime}\n{podnapis}", fontsize=11)
        ax.set_aspect("equal")
        ax.axis("off")

    fig.text(
        0.5, 0.03,
        "Obarvana vozlišča predstavljajo izbrano množico.",
        ha="center", fontsize=10
    )

    pot = SLIKE / ime_datoteke
    fig.savefig(pot, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)

    print("Shranjeno:", pot)

# --------------------------------------------------
# 7. Ustvarjanje slik
# --------------------------------------------------

narisi("cind", "#2563AB", "osnovni_grafi_cind.pdf")
narisi("gamma", "#B8323C", "osnovni_grafi_gamma.pdf")

print("\nVse skice so ustvarjene in optimalnost je preverjena.")