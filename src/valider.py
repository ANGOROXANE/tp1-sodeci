"""Validation de la qualité des relevés SODECI."""

import sys
import pandas as pd
import great_expectations as gx

from src.commun import RACINE, params, ecrire_json


class LotRejete(Exception):
    """Exception déclenchée lorsqu'un lot de données est invalide."""
    pass


def valider(fichier=None):

    # 1. Charger les paramètres
    p = params()
    cfg = p["qualite"]

    # 2. Choisir le fichier à contrôler
    if fichier is None:
        fichier = RACINE / "data" / "brut" / "releves.csv"
    else:
        fichier = RACINE / fichier

    df = pd.read_csv(fichier)

    erreurs = []

    # 3. Définir les colonnes attendues
    colonnes = [
        "compteur_id",
        "commune",
        "date_releve",
        "index_debut",
        "index_fin",
        "consommation_m3",
        "fuite_declaree",
    ]

    schema_valide = list(df.columns) == colonnes

    if not schema_valide:
        erreurs.append("Schema des colonnes incorrect")

    # 4. Initialiser les indicateurs
    taux_nuls = 0.0
    taux_hors_bornes = 0.0
    taux_doublons = 0.0
    taux_index_incoherents = 0.0
    resultat_ge = False

    if schema_valide:

        # 5. Contrôler les valeurs manquantes
        taux_nuls = float(
            df["consommation_m3"].isna().mean()
        )

        if taux_nuls > cfg["tolerance_nuls"]:
            erreurs.append(
                "Taux de valeurs manquantes trop eleve"
            )

        # 6. Contrôler les limites physiques
        hors_bornes = (
            (df["consommation_m3"] < cfg["consommation_min"])
            | (df["consommation_m3"] > cfg["consommation_max"])
        ).fillna(False)

        taux_hors_bornes = float(hors_bornes.mean())

        if taux_hors_bornes > cfg["tolerance_hors_bornes"]:
            erreurs.append(
                "Trop de consommations hors limites physiques"
            )

        # 7. Détecter les doublons
        doublons = df.duplicated(
            subset=["compteur_id", "date_releve"]
        )

        taux_doublons = float(doublons.mean())

        if taux_doublons > cfg["tolerance_doublons"]:
            erreurs.append("Presence de doublons")

        # 8. Vérifier la cohérence des index
        index_incoherents = (
            df["index_fin"] < df["index_debut"]
        ).fillna(False)

        taux_index_incoherents = float(
            index_incoherents.mean()
        )

        if taux_index_incoherents > cfg["tolerance_hors_bornes"]:
            erreurs.append(
                "Trop d'index de fin inferieurs aux index de debut"
            )

        # 9. Contrôles avec Great Expectations
        context = gx.get_context()

        data_source = context.data_sources.add_pandas(
            name="sodeci_source"
        )

        data_asset = data_source.add_dataframe_asset(
            name="releves"
        )

        batch_definition = (
            data_asset.add_batch_definition_whole_dataframe(
                "lot_complet"
            )
        )

        batch = batch_definition.get_batch(
            batch_parameters={"dataframe": df}
        )

        attentes = [
            # Vérifier l'ordre et la présence des colonnes
            gx.expectations.ExpectTableColumnsToMatchOrderedList(
                column_list=colonnes
            ),

            # Vérifier les valeurs manquantes
            gx.expectations.ExpectColumnValuesToNotBeNull(
                column="consommation_m3",
                mostly=1 - cfg["tolerance_nuls"]
            ),

            # Vérifier les limites physiques
            gx.expectations.ExpectColumnValuesToBeBetween(
                column="consommation_m3",
                min_value=cfg["consommation_min"],
                max_value=cfg["consommation_max"],
                mostly=1 - cfg["tolerance_hors_bornes"]
            ),

            # Vérifier l'unicité du couple compteur/date
            gx.expectations.ExpectCompoundColumnsToBeUnique(
                column_list=["compteur_id", "date_releve"],
                mostly=1 - cfg["tolerance_doublons"]
            ),

            # Vérifier les valeurs de fuite déclarée
            gx.expectations.ExpectColumnValuesToBeInSet(
                column="fuite_declaree",
                value_set=[0, 1]
            ),
        ]

        resultats_ge = [
            batch.validate(attente)
            for attente in attentes
        ]

        resultat_ge = all(
            resultat.success for resultat in resultats_ge
        )

        if not resultat_ge:
            erreurs.append(
                "Une ou plusieurs attentes Great Expectations ont echoue"
            )

    # 10. Construire le rapport
    statut = "REJETE" if erreurs else "ACCEPTE"

    rapport = {
        "fichier": str(fichier),
        "nombre_lignes": len(df),
        "taux_nuls": taux_nuls,
        "taux_hors_bornes": taux_hors_bornes,
        "taux_doublons": taux_doublons,
        "taux_index_incoherents": taux_index_incoherents,
        "great_expectations": resultat_ge,
        "erreurs": erreurs,
        "statut": statut,
    }

    # 11. Enregistrer le rapport
    nom_rapport = (
        "validation_corrompue.json"
        if "corrompu" in fichier.name
        else "validation.json"
    )

    ecrire_json(
        RACINE / "artefacts" / nom_rapport,
        rapport
    )

    # 12. Rejeter le lot si nécessaire
    if erreurs:
        print("[validation] Lot rejete.")
        print("[validation] Motifs :", erreurs)

        raise LotRejete(
            "Le lot de donnees ne respecte pas les criteres de qualite."
        )

    print("[validation] Lot accepte.")
    print(f"[validation] Nombre de lignes : {len(df)}")
    print(f"[validation] Statut : {statut}")

    return rapport


if __name__ == "__main__":

    fichier_a_tester = (
        sys.argv[1] if len(sys.argv) > 1 else None
    )

    try:
        valider(fichier_a_tester)

    except LotRejete as erreur:
        print(f"[validation] {erreur}")
        sys.exit(1)