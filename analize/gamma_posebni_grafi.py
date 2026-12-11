
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import networkx as nx
from funkcija_gamma import gamma_12

MAPA = Path(__file__).resolve().parent.parent
IZHOD = MAPA / "rezultati" / "rezultati_gamma_posebni.csv"

# Druzina, stevilka grafa, n, c_ind, graph6
grafi = [
    ("planarni", 1, 4, 3, "C~"),
    ("planarni", 1, 6, 4, "EtTg"),
    ("planarni", 512, 18, 10, "QsP@H_OA?O_b?o?G_C??A??K??w"),
    ("planarni", 830, 18, 10, "QsP@@CRD?O@_?D?A?@O?A??S??w"),
    ("planarni", 2174, 18, 10, "QsP`?oOB?C?Q?O?G_CW?O?AC?CW"),

    ("girth_geng", 1, 14, 8, "M???FAW`agD_K_Q_?"),
    ("girth_geng", 2, 14, 8, "M??CBBOQcWAgM?H_?"),
    ("girth_geng", 3, 14, 8, "M??CB@WpD_@WJ?D_?"),
    ("girth_geng", 3, 18, 10, "Q??????wCoOoOWT?EG?U?BG?a_?"),
    ("girth_geng", 26, 22, 12, "U?????????[?e?`_IGA@_L??K_?Oo?E_?aG??Y??"),
]

rezultati = []

for druzina, oznaka, n, c, g6 in grafi:

    # Obnovimo graf iz zapisa graph6
    G = nx.from_graph6_bytes(g6.encode("ascii"))

    # Preverimo, ali je graf povezan in kubicen
    if (
        G.number_of_nodes() != n
        or not nx.is_connected(G)
        or any(d != 3 for _, d in G.degree())
    ):
        raise ValueError(f"Neveljaven graf: {druzina}, n={n}, graf={oznaka}")

    # Izracun gamma_12
    gama, S = gamma_12(G)

    # Preverimo dominantno mnozico
    if len(S) != gama or not all(
        len(set(G.neighbors(v)) & S) >= (2 if v in S else 1)
        for v in G
    ):
        raise ValueError("Neveljavna dominantna mnozica.")

    # Shranimo rezultate
    rezultati.append({
        "druzina": druzina,
        "graf": oznaka,
        "n": n,
        "c_ind": c,
        "delta": c - n // 2,
        "gamma_12": gama,
        "gamma_minus_c_ind": gama - c,
        "S_gamma": sorted(S),
        "graph6": g6
    })

    print(f"{druzina}, n={n}, graf={oznaka}: "
          f"c_ind={c}, gamma={gama}, "
          f"gamma-c_ind={gama-c}")

# Zapis rezultatov v CSV
with IZHOD.open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rezultati[0]))
    writer.writeheader()
    writer.writerows(rezultati)

# Povzetek primerjave
print("\nPOVZETEK:")

print("Stevilo grafov z gamma > c_ind:",
      sum(r["gamma_minus_c_ind"] > 0 for r in rezultati))

print("Stevilo grafov z gamma = c_ind:",
      sum(r["gamma_minus_c_ind"] == 0 for r in rezultati))

print("Stevilo grafov z gamma < c_ind:",
      sum(r["gamma_minus_c_ind"] < 0 for r in rezultati))

print(f"\nRezultati shranjeni v {IZHOD.name}")
