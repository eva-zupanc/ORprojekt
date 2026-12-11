import csv
import time
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from simulirano_ohlajanje import simulirano_ohlajanje

def shrani_v_csv(rezultat, cas, ime_datoteke=Path(__file__).resolve().parent.parent / 'rezultati' / 'rezultati_ohlajanja.csv'):
    """Doda eno vrstico v CSV datoteko."""
    file_exists = os.path.isfile(ime_datoteke)
    
    # Ključi, ki jih želimo v CSV
    polja = ['n', 'T0', 'T_min', 'alpha', 'L', 'seme', 'st_kratkih_ind_ciklov', 'c_ind', 'delta', 'graph6', 'cas']
    
    with open(ime_datoteke, mode='a', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=polja)
        if not file_exists:
            writer.writeheader()        # napiše glavo, če datoteka še ne obstaja
            
        rezultat['cas'] = cas
        writer.writerow(rezultat)

if __name__ == "__main__":
    # --- NASTAVITVE POSKUSA: poljubno spreminjamo ---
    velikosti_grafov = range(24, 67)    # za katere n-je želimo iskati
    st_ponovitev = 5                    # kolikokrat poženemo za vsak n (različna semena)
    
    print("Začenjam serijo poskusov ...")
    
    for n in velikosti_grafov:
        for s in range(1, st_ponovitev + 1):
            print(f"Poganjam: n={n}, seme={s}")
            
            # Poženemo simulacijo in pri tem beležimo čas izvajanja.
            zacetek = time.time()

            rezultat = simulirano_ohlajanje(n, T0=2.0, T_min=0.1, alpha=0.99, L=50, seme=s, beta=0.01)
            # Parametre pri simuliranem ohlajanju poljubno spreminjamo. 

            konec = time.time()

            # Shranimo rezultat ter porabljen čas v minutah.
            shrani_v_csv(rezultat, (konec-zacetek)/60)
            
            print(f"n = {n}, seme: {s}")
            print(f"  -> Najdena Delta: {rezultat['delta']}, c_ind: {rezultat['c_ind']}")

    print("\nVsi poskusi zaključeni. Rezultati so v 'rezultati/rezultati_ohlajanja.csv'.")