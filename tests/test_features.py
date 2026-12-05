import pandas as pd

from src.features import calculer_features


def test_aucune_fuite_temporelle():
    """Une modification future ne doit pas modifier les features passées."""

    donnees = pd.DataFrame({
        "compteur_id": [1, 1, 1],
        "date_releve": [
            "2024-01-01",
            "2024-02-01",
            "2024-03-01"
        ],
        "consommation_m3": [10.0, 20.0, 30.0]
    })

    # Calcul initial.
    resultat_initial = calculer_features(donnees)

    # Modification de la consommation du mois de mars.
    donnees_modifiees = donnees.copy()
    donnees_modifiees.loc[2, "consommation_m3"] = 300.0

    # Nouveau calcul.
    resultat_modifie = calculer_features(donnees_modifiees)

    # Comparaison des caractéristiques du mois de février.
    fevrier_initial = resultat_initial[
        resultat_initial["date_releve"] == "2024-02-01"
    ]

    fevrier_modifie = resultat_modifie[
        resultat_modifie["date_releve"] == "2024-02-01"
    ]

    colonnes = [
        "ecart_moyenne_historique",
        "ratio_minimum_historique",
        "nombre_mois_historiques"
    ]

    pd.testing.assert_frame_equal(
        fevrier_initial[colonnes].reset_index(drop=True),
        fevrier_modifie[colonnes].reset_index(drop=True)
    )