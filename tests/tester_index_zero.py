"""Test des anomalies d'index : acceptation puis mise en quarantaine."""

import pandas as pd

from src.commun import RACINE
from src.valider import valider, LotRejete
from src.nettoyer import separer

# Lecture des données brutes.
fichier = RACINE / "data" / "brut" / "releves.csv"
df = pd.read_csv(fichier)

# Sélection de 50 lignes sans anomalie d'index initiale.
candidats = df[
    (df["index_debut"] > 0)
    & (df["index_fin"] >= df["index_debut"])
]

indices = candidats.head(50).index

if len(indices) < 50:
    raise ValueError("Impossible de trouver 50 lignes adaptées.")

# Création des anomalies.
df.loc[indices, "index_fin"] = 0

# Enregistrement du lot de test.
fichier_test = RACINE / "data" / "brut" / "releves_index_zero.csv"
df.to_csv(fichier_test, index=False)

print("50 anomalies d'index préparées.")

# Première vérification : la validation doit accepter le lot.
try:
    valider(fichier_test)
    print("VALIDATION : lot accepté.")
except LotRejete:
    print("VALIDATION : lot rejeté.")
    raise

# Deuxième vérification : les anomalies doivent être mises en quarantaine.
propres, quarantaine = separer(df)

print(f"Lignes initiales : {len(df)}")
print(f"Lignes propres : {len(propres)}")
print(f"Lignes en quarantaine : {len(quarantaine)}")
print(
    "Anomalies d'index en quarantaine :",
    int(quarantaine["index_non_croissant"].sum())
)