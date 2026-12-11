
import csv
import sys
from pathlib import Path
from collections import Counter

import networkx as nx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from funkcija_gamma import gamma_12


# NASTAVITVE

DELTA = 3

DRUZINE = [
    "planarni",
    "girth",
    "girth_geng",
    "snarki",
    "petersenovi"
]

MAPA = Path(__file__).resolve().parent.parent

IZHOD = (
    MAPA / "rezultati" /
    f"rezultati_gamma_posebni_delta{DELTA}.csv"
)


# GENERALIZIRANI PETERSENOV GRAF

def petersenov_graf(n, k):
    G = nx.Graph()

    for i in range(n):
        G.add_edge(i, (i + 1) % n)
        G.add_edge(n + i, n + (i + k) % n)
        G.add_edge(i, n + i)

    return G


# POISCEMO USTREZNO G6 DATOTEKO

def poisci_g6(druzina, csv_pot):

    ime = csv_pot.stem.replace("rezultati_", "")

    if druzina == "girth_geng":
        ime = ime.replace("girth", "grafi", 1)

    if ime == "snarki26_girth5":
        ime = "snarki26_5"

    for mapa in [
        MAPA / druzina,
        MAPA / "posebni_grafi" / druzina
    ]:
        for koncnica in [".g6", ".graph6"]:
            pot = mapa / (ime + koncnica)

            if pot.exists():
                return pot

    raise FileNotFoundError(ime)


# PREBEREMO SAMO IZBRANE GRAFE

def preberi_grafe(pot, indeksi):

    stevec = 0

    with pot.open("rb") as f:
        for vrstica in f:
            vrstica = vrstica.strip()

            if not vrstica or vrstica == b">>graph6<<":
                continue

            stevec += 1

            if stevec in indeksi:
                G = nx.from_graph6_bytes(vrstica)
                yield stevec, G

            if stevec >= max(indeksi):
                break


# OBSTOJECI REZULTATI
# Omogoca nadaljevanje po prekinitvi programa.

opravljeni = set()

if IZHOD.exists():
    with IZHOD.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            opravljeni.add((
                r["druzina"],
                r["vir"],
                r["graf"]
            ))


STOLPCI = [
    "druzina",
    "vir",
    "graf",
    "n",
    "c_ind",
    "delta",
    "gamma_12",
    "gamma_minus_c_ind",
    "graph6"
]

statistika = Counter()


# IZRACUN GAME

def analiziraj(druzina, vir, r, G):

    n = G.number_of_nodes()
    c = int(r["c_ind"])

    pricakovani_n = int(r["n"])

    if druzina == "petersenovi":
        pricakovani_n *= 2

    if n != pricakovani_n:
        raise ValueError("Napacno stevilo vozlisc.")

    if c - n // 2 != DELTA:
        raise ValueError("Napacna delta.")

    if not nx.is_connected(G) or any(
        d != 3 for _, d in G.degree()
    ):
        raise ValueError("Graf ni povezan kubicni graf.")

    gama, S = gamma_12(G)

    razlika = gama - c

    writer.writerow({
        "druzina": druzina,
        "vir": vir,
        "graf": r["graf"],
        "n": n,
        "c_ind": c,
        "delta": DELTA,
        "gamma_12": gama,
        "gamma_minus_c_ind": razlika,
        "graph6": nx.to_graph6_bytes(
            G, header=False
        ).decode().strip()
    })

    f_out.flush()

    opravljeni.add((druzina, vir, r["graf"]))

    if razlika > 0:
        statistika["gamma > c_ind"] += 1
    elif razlika == 0:
        statistika["gamma = c_ind"] += 1
    else:
        statistika["gamma < c_ind"] += 1

    print(
        f"{druzina}, n={n}, graf={r['graf']}: "
        f"c_ind={c}, gamma={gama}, "
        f"razlika={razlika}",
        flush=True
    )


# GLAVNI PROGRAM

nova_datoteka = not IZHOD.exists() or IZHOD.stat().st_size == 0

with IZHOD.open(
    "a", encoding="utf-8", newline=""
) as f_out:

    writer = csv.DictWriter(
        f_out, fieldnames=STOLPCI
    )

    if nova_datoteka:
        writer.writeheader()

    for druzina in DRUZINE:

        mapa_csv = MAPA / "posebni_grafi" / druzina

        for csv_pot in sorted(
            mapa_csv.glob("rezultati_*.csv")
        ):

            vir = csv_pot.name

            with csv_pot.open(
                encoding="utf-8-sig"
            ) as f:

                izbrani = [
                    r for r in csv.DictReader(f)
                    if int(r["delta"]) == DELTA
                    and (
                        druzina, vir, r["graf"]
                    ) not in opravljeni
                ]

            if not izbrani:
                continue

            print(
                f"\n{vir}: {len(izbrani)} grafov",
                flush=True
            )

            if druzina == "petersenovi":

                for r in izbrani:
                    G = petersenov_graf(
                        int(r["n"]),
                        int(r["k"])
                    )

                    analiziraj(druzina, vir, r, G)

            else:

                try:
                    pot_g6 = poisci_g6(druzina, csv_pot)
                except FileNotFoundError as e:
                    print(f"MANJKA DATOTEKA: {e}")
                    continue

                vrstice = {
                    int(r["graf"]): r
                    for r in izbrani
                }

                najdeni = set()

                for indeks, G in preberi_grafe(
                    pot_g6, vrstice
                ):
                    analiziraj(
                        druzina, vir, vrstice[indeks], G
                    )
                    najdeni.add(indeks)

                manjkajoci = set(vrstice) - najdeni

                if manjkajoci:
                    print(
                        "Manjkajoci indeksi:",
                        sorted(manjkajoci)
                    )


# KONCNI POVZETEK VSEH SHRANJENIH REZULTATOV

statistika = Counter()

with IZHOD.open(encoding="utf-8") as f:
    for r in csv.DictReader(f):

        razlika = int(r["gamma_minus_c_ind"])

        if razlika > 0:
            statistika["gamma > c_ind"] += 1
        elif razlika == 0:
            statistika["gamma = c_ind"] += 1
        else:
            statistika["gamma < c_ind"] += 1

print("\nKONCNI POVZETEK")
print("Stevilo grafov:", sum(statistika.values()))
print("gamma > c_ind:", statistika["gamma > c_ind"])
print("gamma = c_ind:", statistika["gamma = c_ind"])
print("gamma < c_ind:", statistika["gamma < c_ind"])

print(f"\nRezultati: {IZHOD}")
