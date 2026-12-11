
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

MAPA = Path(__file__).resolve().parent.parent / "rezultati"
SLIKE = MAPA / "slike_gamma"
SLIKE.mkdir(exist_ok=True)

# Branje vseh rezultatov
datoteke = sorted(MAPA.glob("rezultati_gamma_posebni*.csv"))

if not datoteke:
    raise FileNotFoundError("Ni CSV datotek z rezultati.")

df = pd.concat(
    [pd.read_csv(pot) for pot in datoteke],
    ignore_index=True
)

# Odstranimo morebitne ponovljene zapise graph6
df = df.drop_duplicates(
    subset=["druzina", "graph6"]
)

# Izracun razlike
df["razlika"] = df["gamma_12"] - df["c_ind"]

df["primerjava"] = df["razlika"].apply(
    lambda x: "gamma > c_ind" if x > 0
    else "gamma = c_ind" if x == 0
    else "gamma < c_ind"
)

# 1. Splosni rezultati

print("\nSPLOSNI REZULTATI")
print("Stevilo grafov:", len(df))

print(df["primerjava"].value_counts())

print("\nDelezi v odstotkih:")
print(df["primerjava"].value_counts(normalize=True) * 100)

# 2. Rezultati po druzinah

print("\nREZULTATI PO DRUZINAH")

print(pd.crosstab(
    df["druzina"],
    df["primerjava"]
))

# 3. Rezultati glede na delto

print("\nREZULTATI PO DELTI")

print(pd.crosstab(
    df["delta"],
    df["primerjava"]
))

# Primerjava po druzinah in delti

print("\nREZULTATI PO DRUZINAH IN DELTI")

tabela = pd.crosstab(
    [df["druzina"], df["delta"]],
    df["primerjava"]
)

tabela["skupaj"] = tabela.sum(axis=1)

print(tabela)

tabela.to_csv(
    MAPA / "gamma_povzetek_po_druzinah.csv"
)

# 4. Rezultati glede na velikost grafov

print("\nREZULTATI GLEDE NA N")

print(df.groupby("n")["razlika"].agg(
    ["count", "min", "mean", "max"]
))

# 5. Porazdelitev razlik

print("\nPORAZDELITEV RAZLIK")

print(df["razlika"].value_counts().sort_index())

# 6. Grafi, kjer gamma presega c_ind

zanimivi = df[df["razlika"] > 0].sort_values(
    "razlika", ascending=False
)

print("\nGRAFI Z GAMMA > C_IND")

print(zanimivi[
    ["druzina", "n", "graf", "delta",
     "c_ind", "gamma_12", "razlika"]
].to_string(index=False))

zanimivi.to_csv(
    MAPA / "gamma_vecja_od_cind.csv",
    index=False
)

# 7. Graficni prikazi

# Porazdelitev razlik
df["razlika"].value_counts().sort_index().plot(
    kind="bar"
)

plt.xlabel("gamma - c_ind")
plt.ylabel("Stevilo grafov")
plt.title("Porazdelitev razlik")
plt.tight_layout()
plt.savefig(SLIKE / "gamma_porazdelitev.png", dpi=300, bbox_inches="tight")
plt.show()

# Primerjava po druzinah
pd.crosstab(
    df["druzina"],
    df["primerjava"],
    normalize="index"
).mul(100).plot(kind="bar", stacked=True)

plt.ylabel("Delez grafov (%)")
plt.xlabel("Druzina grafov")
plt.title("Primerjava po druzinah grafov")
plt.tight_layout()
plt.savefig(SLIKE / "gamma_po_druzinah.png", dpi=300, bbox_inches="tight")
plt.show()

# Razlika glede na velikost grafa
for druzina, skupina in df.groupby("druzina"):
    plt.scatter(
        skupina["n"],
        skupina["razlika"],
        label=druzina,
        alpha=0.5
    )

plt.axhline(0, linestyle="--")
plt.xlabel("n")
plt.ylabel("gamma - c_ind")
plt.title("Razlika glede na velikost grafa")
plt.legend()
plt.tight_layout()
plt.savefig(SLIKE / "gamma_po_velikosti.png", dpi=300, bbox_inches="tight")
plt.show()

# Primerjava glede na delto
pd.crosstab(
    df["delta"],
    df["primerjava"],
    normalize="index"
).mul(100).plot(kind="bar", stacked=True)

plt.xlabel("Delta")
plt.ylabel("Delez grafov (%)")
plt.title("Primerjava glede na delto")
plt.tight_layout()
plt.savefig(SLIKE / "gamma_po_delti.png", dpi=300, bbox_inches="tight")
plt.show()
