"""Pregled posebnih druzin kubicnih grafov.

Ta program zdruzuje preglede planarnih grafov, snarkov, grafov z velikim
obsegom (girth) in generaliziranih Petersenovih grafov.
Za vse uporablja NetworkX in funkcijo c_ind iz druge datoteke.
Komentarji pojasnjujejo posamezne korake in ne vplivajo na izvajanje.
"""

import csv 
import subprocess  # Omogoca zagon zunanjih programov, na primer plantri in nauty-geng.
from pathlib import Path  # Olajsa sestavljanje poti do map in datotek ne glede na lokacijo projekta.

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import networkx as nx  
from funkcija_c_ind_networkx import c_ind 


# ============================================================================
# NASTAVITVE: tukaj izberemo, kaj zelimo pregledati.
# ============================================================================
DRUZINA = "planarni"  # Moznosti: "planarni", "snarki", "girth_geng", "girth_zbirka", "petersenovi".
N = 16 # Stevilo vozlisc za izbrano druzino; pri Petersenovih grafih se uporablja PETERSEN_N.
GIRTH = 5  # Najmanjsi girth v imenu datoteke za "girth_zbirka"; ne filtrira grafov samodejno.
PETERSEN_N = range(3,11)  # Ustvari P(n,k) za n=31,32,33,34; tak graf ima 2*n vozlisc.
PREPISI_REZULTATE = False  # False: ne prepisuj obstojecega CSV; True: ponovno izracunaj in prepisi.
PREVERI_2_REGULARNOST = True  # Preveri, ali je dobljeni inducirani podgraf na S 2-regularen.
IZPIS_VSAKIH = 10  # Po toliko obdelanih grafih izpisi napredek in zapisi medpomnilnik CSV na disk.

MAPA = Path(__file__).resolve().parent.parent  # Absolutna pot do mape, kjer je shranjen ta program.
PLANTRI = r"C:\msys64\ucrt64\bin\plantri.exe"  # Pot do namescenega generatorja plantri v Windows.


def petersenov_graf(n, k):
    """Sestavi generalizirani Petersenov graf P(n,k) z 2*n vozlisci."""
    G = nx.Graph()  # Ustvari nov prazen, neusmerjen graf.
    for i in range(n):  # Zaporedoma obdelaj indekse 0, 1, ..., n-1.
        G.add_edge(i, (i + 1) % n)  # Povezi zaporedni vozlisci zunanjega cikla; % n sklene cikel.
        G.add_edge(n + i, n + (i + k) % n)  # Dodaj notranje povezave s korakom k.
        G.add_edge(i, n + i)  # Povezi zunanje vozlisce z ustreznim notranjim vozliscem.
    return G  # Vrni pripravljeni Petersenov graf.


def pripravi_podatke():
    """Doloci pot CSV, pripravi vir grafov in vrne imena stolpcev."""

    if DRUZINA == "petersenovi":  # Petersenove grafe sestavimo neposredno, brez datoteke graph6.
        spodnja = PETERSEN_N.start  # Prva vrednost parametra n v izbranem obmocju.
        zgornja = PETERSEN_N.stop - 1  # Zadnja vkljucena vrednost n (zgornja meja range ni vkljucena).
        pot_csv = MAPA / "posebni_grafi" / "petersenovi" / f"rezultati_petersenovi{spodnja}_{zgornja}.csv"  # Izhodna datoteka.

        def iterator():  # Generator: grafe ustvarja sproti, enega za drugim.
            for n in PETERSEN_N:  # Sprehod skozi izbrane vrednosti parametra n.
                for k in range(1, (n - 1) // 2 + 1):  # Preizkusi k od 1 do (n-1)//2.
                    yield f"P({n},{k})", petersenov_graf(n, k), (n, k)  # Vrni oznako, graf in parametra.

        return pot_csv, iterator(), ["graf", "n", "k", "c_ind", "delta"]  # Podatki za glavno zanko.

    if DRUZINA == "planarni":  # Planarne kubicne grafe pridobimo s programom plantri.
        pot_g6 = MAPA / "posebni_grafi" / "planarni" / f"planarni{N}.g6"  # Pot do datoteke graph6 z grafi.
        pot_csv = MAPA / "posebni_grafi" / "planarni" / f"rezultati_planarni{N}.csv"  # Pot do rezultatov.
        if not pot_g6.exists():  # Generiranje je potrebno le, ce datoteke z grafi se ni.
            pot_g6.parent.mkdir(parents=True, exist_ok=True)  # Po potrebi ustvari mapo planarni.
            m = (N + 4) // 2  # Stevilo vozlisc triangulacije, katere dual ima N vozlisc.
            print(f"Generiram planarne grafe z n={N} ...", flush=True)  # Obvestilo v terminalu.
            subprocess.run([PLANTRI, "-dg", str(m), str(pot_g6)], check=True)  # Zazeni plantri in shrani g6.

    elif DRUZINA == "snarki":  # Snarke preberemo iz ze prenesene zbirke graph6.
        pot_g6 = MAPA / "posebni_grafi" / "snarki" / f"snarki{N}.g6"  # Ime vhodne datoteke snarkov.
        pot_csv = MAPA / "posebni_grafi" / "snarki" / f"rezultati_snarki{N}.csv"  # Ime izhodne datoteke rezultatov.

    elif DRUZINA == "girth_zbirka":  # Grafe velikega girtha preberemo iz pripravljene zbirke.
        pot_g6 = MAPA / "posebni_grafi" / "girth" / f"girth{N}_{GIRTH}.g6"  # Vhodna datoteka, dolocena z N in GIRTH.
        pot_csv = MAPA / "posebni_grafi" / "girth" / f"rezultati_girth{N}_{GIRTH}.csv"  # Izhodna datoteka CSV.

    elif DRUZINA == "girth_geng":  # Za girth vsaj 5 grafe po potrebi ustvarimo z nauty-geng.
        pot_g6 = MAPA / "posebni_grafi" / "girth_geng" / f"grafi{N}.g6"
        pot_csv = MAPA / "posebni_grafi" / "girth_geng" / f"rezultati_girth{N}.csv"
        if not pot_g6.exists():  # Ce grafov se ni na disku, jih generiramo.
            pot_g6.parent.mkdir(parents=True, exist_ok=True)
            print(f"Generiram kubicne grafe z girth >= 5, n={N} ...", flush=True)  # Izpis zacetka.
            zacasna = pot_g6.with_suffix(".g6.tmp")  # Najprej zapisujemo v zacasno datoteko.
            try:  # Poskusimo izvesti generiranje in varno shraniti rezultat.
                with zacasna.open("wb") as f:  # Odpri zacasno datoteko za binarno pisanje.
                    subprocess.run(  # Zazeni nauty-geng prek WSL.
                        ["wsl", "nauty-geng", "-c", "-d3", "-D3", "-tf", str(N)],
                        # -c: povezani; -d3/-D3: natanko stopnja 3; -tf: brez ciklov dolzine 3 in 4.
                        stdout=f,  # Rezultat generatorja namesto v terminal zapisi v datoteko.
                        check=True,  # Ce se zunanji program ne izvede uspesno, sprozi napako.
                    )
                zacasna.replace(pot_g6)  # Le po uspesnem generiranju preimenuj v koncno datoteko.
            finally:  # Ta del se izvede tudi, ce je prislo do napake.
                if zacasna.exists():  # Preveri, ali je zacasna datoteka ostala.
                    zacasna.unlink()  # Odstrani nepopolno zacasno datoteko.
    else:  # Ce DRUZINA nima nobene od dovoljenih vrednosti.
        raise ValueError(f"Neznana druzina: {DRUZINA}")  # Pojasni napacno nastavitev.

    if not pot_g6.exists():  # Snarki in zbirke morajo imeti ustrezno vhodno datoteko.
        raise FileNotFoundError(f"Datoteka z grafi ne obstaja: {pot_g6}")  # Javi manjkajoco datoteko.

    def iterator():  # Skupni generator za grafe, zapisane v formatu graph6.
        with pot_g6.open("rb") as f:  # Odpri datoteko v binarnem nacinu.
            zaporedna = 0  # Stevec dejansko prebranih grafov.
            for vrstica in f:  # Preberi naslednjo vrstico, ne pa celotne zbirke v RAM.
                vrstica = vrstica.strip()  # Odstrani oznake za novo vrstico in presledke.
                if not vrstica or vrstica == b">>graph6<<":  # Preskoci prazne vrstice ali glavo.
                    continue  # Nadaljuj z naslednjo vrstico.
                zaporedna += 1  # Povecaj zaporedno stevilko grafa.
                yield zaporedna, nx.from_graph6_bytes(vrstica), None  # Vrni stevilko, graf in brez parametrov.

    return pot_csv, iterator(), ["graf", "n", "c_ind", "delta"]  # Vrni vir grafov in glavo CSV.


def main():
    """Izvede izbrani pregled, shranjuje rezultate in izpise najmanjso delto."""

    # Najprej dolocimo pot rezultatov; tako jih ne prepisemo po nesreci.
    if DRUZINA == "petersenovi":  # Za Petersenove grafe ime temelji na obmocju parametra n.
        pot_csv_pred = MAPA / "posebni_grafi" / "petersenovi" / (  # Sestavi pot do izhodne datoteke.
            f"rezultati_petersenovi{PETERSEN_N.start}_{PETERSEN_N.stop - 1}.csv"
        )
    elif DRUZINA == "planarni":  # Primer za planarne grafe.
        pot_csv_pred = MAPA / "posebni_grafi" / "planarni" / f"rezultati_planarni{N}.csv"
    elif DRUZINA == "snarki":  # Primer za snarke.
        pot_csv_pred = MAPA / "posebni_grafi" / "snarki" / f"rezultati_snarki{N}.csv"
    elif DRUZINA == "girth_zbirka":  # Primer za prenesene zbirke velikega girtha.
        pot_csv_pred = MAPA / "posebni_grafi" / "girth" / f"rezultati_girth{N}_{GIRTH}.csv"
    elif DRUZINA == "girth_geng":  # Primer za grafe, ki jih generira nauty-geng.
        pot_csv_pred = MAPA / "posebni_grafi" / "girth_geng" / f"rezultati_girth{N}.csv"
    else:  # Neveljavna izbira druzine grafov.
        raise ValueError(f"Neznana druzina: {DRUZINA}")

    
    if pot_csv_pred.exists() and not PREPISI_REZULTATE:
        print(f"Rezultati ze obstajajo: {pot_csv_pred}")

        # Preberemo obstojece rezultate iz CSV.
        with open(pot_csv_pred, "r", encoding="utf-8-sig", newline="") as f:
            rezultati = list(csv.DictReader(f))

        if not rezultati:
            raise ValueError("CSV ne vsebuje rezultatov.")

        # Poiscemo najmanjso delto.
        min_delta = min(int(r["delta"]) for r in rezultati)

        # Poiscemo vse grafe z najmanjso delto.
        najboljsi = [
            r for r in rezultati
            if int(r["delta"]) == min_delta
        ]

        # Pripravimo povzetek.
        from datetime import datetime

        besedilo = (
            f"\n{'=' * 50}\n"
            f"Datum: {datetime.now():%d.%m.%Y %H:%M}\n"
            f"Druzina: {DRUZINA}, N = {list(PETERSEN_N) if DRUZINA == 'petersenovi' else N}\n"
            f"Stevilo pregledanih grafov: {len(rezultati)}\n"
            f"Najmanjsa delta: {min_delta}\n"
            f"Stevilo grafov z najmanjso delto: {len(najboljsi)}\n"
            f"Najboljsi grafi:\n"
        )

        for r in najboljsi:
            besedilo += (
                f"  {r['graf']}: c_ind={r['c_ind']}, "
                f"delta={r['delta']}\n"
            )

        # Povzetek izpisemo v terminal.
        print(besedilo)

        # Povzetek dodamo v skupno TXT datoteko.
        pot_povzetkov = MAPA / "rezultati" / "povzetki_posebnih_grafov.txt"

        with open(pot_povzetkov, "a", encoding="utf-8") as f:
            f.write(besedilo)

        return


    pot_csv, grafi, glava = pripravi_podatke()  # Pripravi vhodne grafe, izhodno pot in stolpce.
    pot_csv.parent.mkdir(parents=True, exist_ok=True)  # Po potrebi ustvari mapo za CSV.
    stevilo = 0  # Stevec obdelanih grafov.
    min_delta = None  # Najmanjsa delta; na zacetku se je ne poznamo.
    najboljsi = []  # Sem bomo shranjevali grafe z doslej najmanjso delto.

    with pot_csv.open("w", newline="", encoding="utf-8") as f:  # Odpri CSV za pisanje (morebiten obstojeci se prepise).
        writer = csv.writer(f)  # Pripravi zapisovanje vrstic v obliki CSV.
        writer.writerow(glava)  # Zapisi naslove stolpcev.

        for oznaka, G, parametri in grafi:  # Po vrsti obdeluj grafe iz izbrane druzine.
            stevilo += 1  # Povecaj stevilo pregledanih grafov.
            n_voz = G.number_of_nodes()  # Prestej vozlisca trenutnega grafa.
            vrednost, S = c_ind(G)  # Izracunaj najvecjo inducirano 2-regularno mnozico in njeno velikost.
            delta = vrednost - n_voz // 2  # Izracunaj delta(G) = c_ind(G) - n/2.

            if PREVERI_2_REGULARNOST and not all(  # Po zelji preveri dobljeno mnozico S.
                stopnja == 2 for _, stopnja in G.subgraph(S).degree()  # Vsako vozlisce v G[S] mora imeti stopnjo 2.
            ):
                raise ValueError(f"Napacna 2-regularnost pri grafu {oznaka}")  # Opozori na neveljaven rezultat.

            if DRUZINA == "petersenovi":  # Pri P(n,k) shranimo tudi oba parametra.
                pn, pk = parametri  # Razpakiraj par (n,k).
                writer.writerow([oznaka, pn, pk, vrednost, delta])  # Zapisi rezultat Petersenovega grafa.
            else:  # Pri drugih druzinah uporabimo obicajno strukturo CSV.
                writer.writerow([oznaka, n_voz, vrednost, delta])  # Zapisi oznako, stevilo vozlisc, c_ind in delto.

            if min_delta is None or delta < min_delta:  # Smo nasli prvo ali novo najmanjso delto?
                min_delta = delta  # Posodobi trenutno najmanjso delto.
                najboljsi = [(oznaka, n_voz, vrednost, delta)]  # Zamenjaj stare najboljse z novim grafom.
            elif delta == min_delta:  # Ima trenutni graf enako najmanjso delto?
                najboljsi.append((oznaka, n_voz, vrednost, delta))  # Dodaj tudi njega med najboljse.

            if stevilo % IZPIS_VSAKIH == 0:  # Ob vsakem dosezenem intervalu izpisi napredek.
                f.flush()  # Poslji medpomnjene zapise CSV v operacijski sistem.
                print(f"Pregledanih {stevilo} grafov, najmanjsa delta: {min_delta}", flush=True)

        f.flush()  # Ob koncu zanke poskrbi, da so vsi rezultati zapisani.

    print("\nNAJMANJSA NAJDENA DELTA:")  # Naslov prvega povzetka.
    for oznaka, n_voz, vrednost, delta in najboljsi:  # Izpisi vse grafe z najmanjso delto.
        print(f"Graf {oznaka}: n={n_voz}, c_ind={vrednost}, delta={delta}")
    print("\nPOVZETEK:")  # Naslov splosnega povzetka.
    print("Druzina:", DRUZINA)  # Katera druzina grafov je bila pregledana.
    print("Stevilo pregledanih grafov:", stevilo)  # Koliko grafov smo obdelali.
    print("Najmanjsa delta:", min_delta)  # Najmanjsa najdena vrednost c_ind(G)-n/2.
    print("Stevilo grafov z najmanjso delto:", len(najboljsi))  # Koliko grafov doseze minimum.
    print("Rezultati:", pot_csv)  # Kje se nahaja zapis CSV.


    # Shranimo povzetek v skupno TXT datoteko.
    from datetime import datetime

    pot_povzetkov = MAPA / "rezultati" / "povzetki_posebnih_grafov.txt"

    with open(pot_povzetkov, "a", encoding="utf-8") as f:
        f.write(f"\n{'=' * 50}\n")
        f.write(f"Datum: {datetime.now():%d.%m.%Y %H:%M}\n")
        f.write(f"Druzina: {DRUZINA}, N = {list(PETERSEN_N) if DRUZINA == 'petersenovi' else N}\n")
        f.write(f"Stevilo pregledanih grafov: {stevilo}\n")
        f.write(f"Najmanjsa delta: {min_delta}\n")
        f.write(f"Stevilo grafov z najmanjso delto: {len(najboljsi)}\n")
        f.write(f"Najboljsi grafi: {najboljsi}\n")


if __name__ == "__main__":
    main()
