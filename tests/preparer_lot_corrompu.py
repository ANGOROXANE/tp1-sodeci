"""Préparation d'un lot corrompu pour tester la validation."""

import pandas as pd
from pathlib import Path

# Chemin du projet.
RACINE = Path(__file__).resolve().parent.parent

# Fichier original.
fichier_original = RACINE / "data" / "brut" / "releves.csv"

# Copie destinée au test.
fichier_corrompu = RACINE / "data" / "brut" / "releves_corrompus.csv"

# Lecture des données originales.
df = pd.read_csv(fichier_original)

# Nombre de lignes de la commune d'Abobo avant modification.
nombre_abobo = (df["commune"] == "Abobo").sum()

# Multiplication des consommations d'Abobo par 1 000.
masque_abobo = df["commune"] == "Abobo"
df.loc[masque_abobo, "consommation_m3"] *= 1000

# Enregistrement dans un nouveau fichier.
df.to_csv(fichier_corrompu, index=False)

print("Lot corrompu préparé avec succès.")
print(f"Nombre de lignes Abobo modifiées : {nombre_abobo}")
print(f"Fichier créé : {fichier_corrompu}")