"""Nettoyage et mise en quarantaine des relevés SODECI."""

import pandas as pd

from src.commun import RACINE, params, ecrire_json, empreinte


def motifs(df):
    """Identifie les anomalies présentes dans chaque relevé."""

    cfg = params()["qualite"]

    anomalies = pd.DataFrame(index=df.index)

    # 1. Consommation manquante
    anomalies["valeur_manquante"] = (
        df["consommation_m3"].isna()
    )

    # 2. Consommation hors limites physiques
    anomalies["hors_bornes"] = (
        (df["consommation_m3"] < cfg["consommation_min"])
        | (df["consommation_m3"] > cfg["consommation_max"])
    ).fillna(False)

    # 3. Index de fin inférieur ou égal à l'index de début
    anomalies["index_non_croissant"] = (
        df["index_fin"] < df["index_debut"]
    ).fillna(False)

    # 4. Doublons sur le compteur et la date
    anomalies["doublon"] = df.duplicated(
        subset=["compteur_id", "date_releve"],
        keep="first"
    )

    return anomalies


def separer(df):
    """Sépare les relevés propres des relevés à mettre en quarantaine."""

    anomalies = motifs(df)

    # Une ligne est en quarantaine si elle présente au moins une anomalie
    a_quarantainer = anomalies.any(axis=1)

    propres = df.loc[~a_quarantainer].copy()

    quarantaine = df.loc[a_quarantainer].copy()

    # Ajouter les motifs d'anomalie à chaque ligne rejetée
    motifs_quarantaine = anomalies.loc[a_quarantainer]

    for colonne in motifs_quarantaine.columns:
        quarantaine[colonne] = motifs_quarantaine[colonne]

    return propres, quarantaine


def nettoyer():

    # 1. Charger les données brutes
    fichier = RACINE / "data" / "brut" / "releves.csv"
    df = pd.read_csv(fichier)

    # 2. Séparer les données
    propres, quarantaine = separer(df)

    # 3. Créer les dossiers de sortie
    dossier_propre = RACINE / "data" / "propre"
    dossier_quarantaine = RACINE / "data" / "quarantaine"

    dossier_propre.mkdir(parents=True, exist_ok=True)
    dossier_quarantaine.mkdir(parents=True, exist_ok=True)

    # 4. Enregistrer les deux fichiers
    propres.to_csv(
        dossier_propre / "releves_propres.csv",
        index=False
    )

    quarantaine.to_csv(
        dossier_quarantaine / "releves_quarantaine.csv",
        index=False
    )

    # 5. Calculer le nombre d'anomalies par motif
    colonnes_motifs = [
        "valeur_manquante",
        "hors_bornes",
        "index_non_croissant",
        "doublon"
    ]

    details = {
        motif: int(quarantaine[motif].sum())
        for motif in colonnes_motifs
    }

    # 6. Vérifier la conservation des lignes
    conservation = len(propres) + len(quarantaine) == len(df)

    # 7. Construire le rapport
    rapport = {
        "nombre_initial": len(df),
        "nombre_propre": len(propres),
        "nombre_quarantaine": len(quarantaine),
        "taux_quarantaine": len(quarantaine) / len(df),
        "details_anomalies": details,
        "conservation_lignes": conservation,
        "empreinte_donnees_propres": empreinte(propres),
        "statut": "TERMINE" if conservation else "ERREUR"
    }

    # 8. Enregistrer le rapport
    ecrire_json(
        RACINE / "artefacts" / "quarantaine.json",
        rapport
    )

    print("[nettoyage] Nombre initial :", len(df))
    print("[nettoyage] Donnees propres :", len(propres))
    print("[nettoyage] En quarantaine :", len(quarantaine))
    print("[nettoyage] Details :", details)
    print("[nettoyage] Conservation des lignes :", conservation)


if __name__ == "__main__":
    nettoyer()