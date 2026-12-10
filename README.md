# Projekt 8: Inducirani 2-regularni podgrafi kubičnih grafov

Projekt pri operacijskih raziskavah. Z računalniškimi metodami preverjamo domnevo, da za kubični graf G z n vozlišči velja c_ind(G) ≥ n/2.

## Cilji

- Natančen izračun c_ind(G), velikosti največjega induciranega 2-regularnega podgrafa, s celoštevilskim linearnim programiranjem (ILP).
- Analiza posebnih družin kubičnih grafov (snarki, ravninski grafi, grafi z velikim girthom in posplošeni Petersenovi grafi).
- Iskanje grafov s čim manjšo razliko Δ(G) = c_ind(G) − n/2 s simuliranim ohlajanjem.
- Izračun števila (1,2)-dominacije γ₁,₂(G) in primerjava s c_ind(G).
- Primerjava hitrosti reševalnikov HiGHS in SCIP ter optimizacija nastavitev SCIP.
- Oblikovanje močnejših domnev za posamezne družine kubičnih grafov na podlagi dobljenih rezultatov.

## Namestitev

V terminalu v glavni mapi projekta namestimo potrebne Pythonove knjižnice:

```bash
python -m pip install networkx rustworkx numpy scipy pyscipopt matplotlib
```

Za generiranje nekaterih posebnih družin grafov potrebujemo tudi zunanja programa `nauty-geng` in `plantri` oziroma vhodne zbirke grafov v formatu graph6 (npr. [House of Graphs](https://houseofgraphs.org/)). Te datoteke niso nujno vključene v repozitorij. Poti do zunanjih programov prilagodimo svojemu okolju.

## Struktura projekta

| Datoteka ali mapa | Namen |
|---|---|
| `funkcija_c_ind.py` | Glavna implementacija c_ind s SCIP in izklopljenim generiranjem rezov; podpira NetworkX in rustworkx. |
| `funkcija_c_ind_networkx.py` | Referenčna implementacija s SciPy/HiGHS. |
| `funkcija_gamma.py` | Natančen izračun γ₁,₂(G) in optimalne množice. |
| `simulirano_ohlajanje.py` | Algoritem simuliranega ohlajanja. |
| `osnovni_grafi.py` | Preizkus na petih znanih kubičnih grafih. |
| `analize/` | Primerjava parametrov, analiza posebnih in večjih grafov ter grafični prikazi rezultatov. |
| `analize/posebni_grafi.py` | Skupni program za analizo posebnih družin grafov. |
| `analize/primerjava_gamma.py` | Izračun gama za grafe iz ohlajanja in primerjava s c_ind. |
| `analize/trilobiti.py` | Analiza družine trilobitov. |
| `analize/novi_grafi.py` | Analiza nove družine grafov H(k). |
| `analize/vecji_grafi.py` | Analiza večjih kubičnih grafov. |
| `analize/izris_rezultatov.py` | Priprava grafikonov in izris izbranih podgrafov. |
| `Testne datoteke/` | Testiranje implementacij in rezultati primerjave solverjev. |
| `Testne datoteke/poskus_simulirano_ohlajanje.py` | Zagon serije poskusov ohlajanja. |
| `Testne datoteke/primerjava_solverjev.py` | Primerjava HiGHS in SCIP. |
| `Testne datoteke/optimizacija_scip.py` | Primerjava nastavitev SCIP. |
| `posebni_grafi/` | Podatki in rezultati za snarke, planarne, Petersenove grafe in grafe z velikim girthom. |
| `rezultati/` | Rezultati simuliranega ohlajanja, analize gama, trilobitov, grafov H(k) in večjih kubičnih grafov. |
| `rezultati/povzetki_posebnih_grafov.txt` | Povzetki rezultatov pregledanih posebnih družin grafov. |
| `rezultati/posebni_delta1.txt` | Podatki o posebnih grafih z vrednostjo Δ(G) = 1. |
| `slike_rezultatov/` | Grafični prikazi rezultatov (PNG in SVG). |
| `porocilo/porocilo.tex`, `porocilo/porocilo.pdf` | Poročilo projekta v LaTeXu in PDF. |
| `arhiv/` | Prvotni načrt projekta. |

## Uporaba

### Testiranje

```bash
python osnovni_grafi.py
python "Testne datoteke/test_c_ind_scip_fast.py"
python "Testne datoteke/test_gamma.py"
python "Testne datoteke/test_gamma_rustworkx.py"
```

### Posebne družine grafov

V datoteki `analize/posebni_grafi.py` nastavimo družino grafov, red in po potrebi girth ter poti do vhodnih datotek oziroma generatorjev. Nato zaženemo:

```bash
python analize/posebni_grafi.py
```

### Simulirano ohlajanje

V datoteki `Testne datoteke/poskus_simulirano_ohlajanje.py` nastavimo rede grafov, število ponovitev in parametre ohlajanja, nato zaženemo:

```bash
python "Testne datoteke/poskus_simulirano_ohlajanje.py"
```

Poskusi so lahko računsko zahtevni; rezultati se dodajajo v `rezultati/rezultati_ohlajanja.csv`. Za izbiro reševalnika preverimo import funkcije c_ind v `simulirano_ohlajanje.py`.

### Primerjava parametrov, reševalnikov in grafični prikazi

```bash
python analize/primerjava_gamma.py
python "Testne datoteke/primerjava_solverjev.py" --vecji
python "Testne datoteke/optimizacija_scip.py"
python analize/izris_rezultatov.py
```

Prvi program prebere `rezultati/rezultati_ohlajanja.csv` in ustvari `rezultati/rezultati_gamma.csv`. Programa za merjenje hitrosti ustvarita `Testne datoteke/rezultati_solverjev.csv` in `Testne datoteke/rezultati_nastavitev_scip.csv`. Zadnji program iz obstoječih rezultatov pripravi slike v mapi `slike_rezultatov/`.

Ponovni zagon analiz lahko prepiše njihove izhodne CSV-je in slike. Časi reševanja so odvisni od računalnika, različic knjižnic in izbranih grafov.

## Poročilo

```bash
cd porocilo
latexmk -pdf porocilo.tex
cd ..
```

Dosedanje metode in rezultati so opisani v [poročilu](porocilo/porocilo.pdf). Izvorna datoteka je `porocilo/porocilo.tex`; za prevajanje morajo biti na voljo tudi slike iz mape `slike_rezultatov/`.

Natančen ILP izračun določi optimum za posamezen graf, simulirano ohlajanje pa je hevristika za iskanje zanimivih grafov. Računalniški rezultati za končen vzorec ne predstavljajo splošnega dokaza domneve.
