import networkx as nx
import csv

import csv

rezultati = []
    
with open('rezultati/rezultati_ohlajanja.csv', mode='r', encoding='utf-8') as file:
    reader = csv.DictReader(file)
        
    for vrstica in reader:
        vnos = {
            'n': int(vrstica['n']),
            'seme': int(vrstica['seme']),
            'delta': float(vrstica['delta']),
            'graph6': vrstica['graph6']
        }
        rezultati.append(vnos)
            
for i, vnos in enumerate(rezultati):
    g = vnos['graph6']
    G = nx.from_graph6_bytes(g.encode('ascii'))

    # Preverimo trikotnike:
    trikotniki = sum(nx.triangles(G).values()) // 3
    vnos['st_trikotnikov'] = trikotniki

    # Preverimo dvodelnost:
    je_dvodelen = nx.is_bipartite(G)
    vnos['je_dvodelen'] = je_dvodelen

    # Preverimo mostove:
    mostovi = nx.has_bridges(G)
    vnos['most'] = mostovi

# --- IZPIS REZULTATOV ---
print("Iskanje trikotnikov:")
for vnos in rezultati:
    if vnos['delta'] <= 3:
        print(f"n={vnos['n']}, seme={vnos['seme']}, delta={vnos['delta']}, stevilo_trikotnikov={vnos['st_trikotnikov']}")

print("Preverjanje dvodelnosti:")
for vnos in rezultati:
    if vnos['je_dvodelen']:
        print(f"n={vnos['n']}, seme={vnos['seme']}, delta={vnos['delta']}")

print("Preverjanje mostov:")
for vnos in rezultati:
    if vnos['most']:
        print(f"n={vnos['n']}, seme={vnos['seme']}, delta={vnos['delta']}")