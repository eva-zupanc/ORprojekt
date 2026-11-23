import networkx as nx
from funkcija_c_ind_networkx import c_ind
import csv

N = 28
girth = 6
grafi = nx.read_graph6(f"girth/girth{N}_{girth}.g6")

print("Stevilo grafov:", len(grafi))

rezultati = []

for i, G in enumerate(grafi, start=1):
    n = G.number_of_nodes()
    c, S = c_ind(G)
    delta = c - n // 2
    rezultati.append([i, n, c, delta])
    print(f"Graf {i}: n = {n}, c_ind = {c}, delta = {delta}")

min_delta = min(r[3] for r in rezultati)
najboljsi_grafi = [r for r in rezultati if r[3] == min_delta]
print("Najmanjsa delta:", min_delta)
print("Stevilo grafov z najmanjso delto:", len(najboljsi_grafi))
print("\nNAJMANJSA NAJDENA DELTA:")

for i, n, c, delta in najboljsi_grafi:
    print(f"Graf {i}: n={n}, c_ind={c}, delta={delta}")

with open(f"girth/rezultati_girth{N}_{girth}.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["graf", "n", "c_ind", "delta"])
    writer.writerows(rezultati)

print("\nPOVZETEK:")
print("Stevilo pregledanih grafov:", len(grafi))
print("Najmanjsa delta:", min_delta)
print("Stevilo grafov z najmanjso delto:", len(najboljsi_grafi))

# girth 6, N =26
# POVZETEK:
# Stevilo pregledanih grafov: 181227
# Najmanjsa delta: 3
# Stevilo grafov z najmanjso delto: 258

# girth 7, N = 30
# POVZETEK:
# Stevilo pregledanih grafov: 546
# Najmanjsa delta: 5
# Stevilo grafov z najmanjso delto: 12

# girth 7, N = 32
# NAJMANJSA NAJDENA DELTA:
# Graf 25892: n=32, c_ind=21, delta=5
# Graf 30344: n=32, c_ind=21, delta=5
# Graf 30364: n=32, c_ind=21, delta=5
# Graf 30367: n=32, c_ind=21, delta=5
# POVZETEK:
# Stevilo pregledanih grafov: 30368
# Najmanjsa delta: 5
# Stevilo grafov z najmanjso delto: 4

# girth 8, N = 42
# POVZETEK:
# Stevilo pregledanih grafov: 4337
# Najmanjsa delta: 6
# Stevilo grafov z najmanjso delto: 1

# girth 8, N = 44
# POVZETEK:
# Stevilo pregledanih grafov: 266362
# Najmanjsa delta: 6
# Stevilo grafov z najmanjso delto: 2