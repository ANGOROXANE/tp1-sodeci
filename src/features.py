"""Création des variables explicatives sans fuite temporelle."""

import numpy as np
import pandas as pd

from src.commun import RACINE, ecrire_json, empreinte


def calculer_features(df):
    """Calcule les features en utilisant uniquement les mois précédents."""

    df = df.copy()
    df["date_releve"] = pd.to_datetime(df["date_releve"])
    df = df.sort_values(
        by=["compteur_id", "date_releve"]
    ).copy()

    groupe = df.groupby("compteur_id")["consommation_m3"]

    # Le décalage permet d'exclure le mois actuel de l'historique.
    moyenne_historique = groupe.transform(
        lambda serie: serie.shift(1).expanding().mean()
    )

    minimum_historique = groupe.transform(
        lambda serie: serie.shift(1).expanding().min()
    )

    nombre_mois = groupe.transform(
        lambda serie: serie.shift(1).expanding().count()
    )

    df["ecart_moyenne_historique"] = (
        df["consommation_m3"] - moyenne_historique
    )

    df["ratio_minimum_historique"] = np.where(
        minimum_historique > 0,
        df["consommation_m3"] / minimum_historique,
        np.nan
    )

    df["nombre_mois_historiques"] = nombre_mois

    df["scorable"] = (
        (df["nombre_mois_historiques"] >= 1)
        & df["ecart_moyenne_historique"].notna()
        & df["ratio_minimum_historique"].notna()
    )

    return df


def creer_features():
    """Lit les données propres et produit les fichiers de features."""

    fichier = RACINE / "data" / "propre" / "releves_propres.csv"
    df = pd.read_csv(fichier)

    df_features = calculer_features(df)

    scorables = df_features[df_features["scorable"]].copy()
    non_scorables = df_features[~df_features["scorable"]].copy()

    dossier = RACINE / "data" / "features"
    dossier.mkdir(parents=True, exist_ok=True)

    scorables.to_csv(
        dossier / "releves_features.csv", index=False
    )

    non_scorables.to_csv(
        dossier / "releves_non_scorables.csv", index=False
    )

    rapport = {
        "nombre_total": len(df_features),
        "nombre_scorable": len(scorables),
        "nombre_non_scorable": len(non_scorables),
        "fuite_temporelle": False,
        "empreinte_features": empreinte(scorables),
    }

    ecrire_json(
        RACINE / "artefacts" / "features.json",
        rapport
    )

    print(f"[features] Nombre total : {len(df_features)}")
    print(f"[features] Lignes scorables : {len(scorables)}")
    print(f"[features] Lignes non scorables : {len(non_scorables)}")
    print("[features] Calcul terminé.")

    return scorables


if __name__ == "__main__":
    creer_features()