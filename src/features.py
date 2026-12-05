"""Création des variables explicatives sans fuite temporelle."""

import numpy as np
import pandas as pd

from src.commun import RACINE, ecrire_json, empreinte


def creer_features():

    # 1. Charger les données propres
    fichier = RACINE / "data" / "propre" / "releves_propres.csv"
    df = pd.read_csv(fichier)

    # 2. Convertir les dates
    df["date_releve"] = pd.to_datetime(df["date_releve"])

    # 3. Trier les données par compteur et par date
    df = df.sort_values(
        by=["compteur_id", "date_releve"]
    ).copy()

    # 4. Calculer l'historique en excluant le mois actuel
    historique = df.groupby("compteur_id")["consommation_m3"].transform(
        lambda serie: serie.shift(1)
    )

    # 5. Calculer la moyenne historique
    moyenne_historique = (
        historique.groupby(df["compteur_id"])
        .expanding()
        .mean()
        .reset_index(level=0, drop=True)
    )

    # 6. Calculer le minimum historique
    minimum_historique = (
        historique.groupby(df["compteur_id"])
        .expanding()
        .min()
        .reset_index(level=0, drop=True)
    )

    # 7. Compter les mois historiques disponibles
    nombre_mois = (
        historique.groupby(df["compteur_id"])
        .expanding()
        .count()
        .reset_index(level=0, drop=True)
    )

    # 8. Créer les trois features
    df["ecart_moyenne_historique"] = (
        df["consommation_m3"] - moyenne_historique
    )

    df["ratio_minimum_historique"] = np.where(
        minimum_historique > 0,
        df["consommation_m3"] / minimum_historique,
        np.nan
    )

    df["nombre_mois_historiques"] = nombre_mois

    # 9. Identifier les lignes qui peuvent être évaluées
    df["scorable"] = (
        (df["nombre_mois_historiques"] >= 1)
        & df["ecart_moyenne_historique"].notna()
        & df["ratio_minimum_historique"].notna()
    )

    # 10. Séparer les lignes scorables
    scorables = df[df["scorable"]].copy()

    non_scorables = df[~df["scorable"]].copy()

    # 11. Enregistrer les résultats
    dossier = RACINE / "data" / "features"
    dossier.mkdir(parents=True, exist_ok=True)

    scorables.to_csv(
        dossier / "releves_features.csv",
        index=False
    )

    non_scorables.to_csv(
        dossier / "releves_non_scorables.csv",
        index=False
    )

    # 12. Créer un rapport
    rapport = {
        "nombre_total": len(df),
        "nombre_scorable": len(scorables),
        "nombre_non_scorable": len(non_scorables),
        "fuite_temporelle": False,
        "empreinte_features": empreinte(scorables),
    }

    ecrire_json(
        RACINE / "artefacts" / "features.json",
        rapport
    )

    print("[features] Nombre total :", len(df))
    print("[features] Lignes scorables :", len(scorables))
    print("[features] Lignes non scorables :", len(non_scorables))
    print("[features] Fuite temporelle : aucune")

    return scorables


if __name__ == "__main__":
    creer_features()