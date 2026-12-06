# RAPPORT — TP1 SODECI : pipeline de détection de fuites

Pipeline DVC en sept étapes : `generer`, `valider`, `nettoyer`, `features`, `entrainer`, `surveiller`, `lignage`. Chiffres issus d'une exécution de `dvc repro` (graine 42) : 1 200 compteurs × 24 mois = 28 800 relevés.

## 1. Où passe la frontière entre contrôle de lot et contrôle de ligne ?

- **Lot (`valider.py`) : bloquant.** Il juge le lot entier et le rejette si un taux dépasse sa tolérance de `params.yaml` : 3 % de valeurs nulles, 1 % hors bornes, 1 % d'index incohérents, 0 doublon, plus 10 attentes Great Expectations sur le schéma.
- **Ligne (`nettoyer.py`) : non bloquant.** Il isole chaque relevé défaillant dans `data/quarantaine/` sans rien supprimer (propres + quarantaine = brut, vérifié à chaque exécution). Résultat : 27 944 propres, 856 en quarantaine (2,97 %), dont 745 valeurs manquantes et 111 index non croissants.

**Pourquoi.** Un défaut diffus (extraction cassée, colonne décalée) rend tout le lot suspect : on s'arrête. Un relevé isolé manquant ne justifie pas d'arrêter 28 000 lignes saines : on l'écarte et on garde la trace.

**Ce que ça coûte.** Les tolérances sont fixées à la main, pas calibrées sur un historique. Les valeurs manquantes sont à 2,59 % pour une tolérance de 3 % : le lot passe, mais avec peu de marge. Les lignes en quarantaine ne sont pas réparées, seulement mises de côté.

## 2. Entraînement, coupure chronologique et règle naïve

**Coupure.** Les 18 premiers mois entraînent (19 765 lignes), les 6 derniers testent (6 979 lignes), coupure au 2025-07-01. Un découpage aléatoire ferait apprendre au modèle sur des mois postérieurs à ceux qu'il doit prédire, ce qui gonfle l'AUC. Le taux de fuite passe de 3,0 % à l'entraînement à 7,6 % au test : le split chronologique expose ce décalage, un split aléatoire le masquerait. Coût : une seule fenêtre de test, et un point de coupure choisi (75/25) sans validation croisée temporelle.

**Modèle.** Régression logistique (`class_weight=balanced`) sur trois variables : écart à la moyenne historique, rapport au minimum historique, nombre de mois d'historique. Le choix d'un modèle simple est volontaire : lisible et rapide à auditer.

**Règle naïve retenue.** *Alerte si la consommation du mois dépasse 2 fois le minimum historique du compteur* (`ratio_minimum_historique > 2`). Le facteur 2 vient d'un essai : à 1,5, la règle émet 1 428 alertes dont 905 fausses (63 %) ; à 2, elle en émet 477 dont 9 fausses.

| Au test (6 979 lignes) | Modèle | Règle naïve |
|---|---|---|
| AUC | 0,9934 | 0,9930 |
| Alertes émises | 477 | 477 |
| Fausses alertes | 6 (1,26 %) | 9 (1,89 %) |

**Portes bloquantes.** (1) AUC supérieure à 0,90 ; (2) AUC supérieure à celle de la règle naïve. Si l'une échoue, `entrainer.py` lève `ModeleRejete`, DVC échoue et le modèle n'est pas promu (testé avec un seuil de 0,999).

**Limites assumées.** Le seuil de 0,90 est bas : même la règle naïve atteint 0,99 sur ces données simulées, donc la porte protège d'une régression grave mais pas d'une dégradation modeste. L'écart avec la règle naïve est de 0,0004 : le modèle ne la bat que de justesse, et cette porte pourrait échouer avec une autre graine. En production, la règle naïve, moins chère et plus explicable, resterait un concurrent sérieux.

## 3. Seuil d'alerte sur la quarantaine : 4 %

**Base.** Le taux observé est de 2,97 %. Le contrôle de lot ne bloque que si *un seul* motif dépasse sa tolérance ; la quarantaine totale peut donc monter vers 5 % (3 % + 1 % + 1 %) sans qu'aucune porte ne se déclenche. Le seuil à 4 % se place entre le niveau normal et ce plafond : il alerte avant le blocage.

**Alerte, pas blocage.** `surveiller.py` écrit `artefacts/surveillance.json` et affiche `[ALERTE]`, mais se termine avec le code 0 et aucune étape n'en dépend. Vérifié avec un seuil de test à 1 % : l'alerte apparaît, le pipeline continue. Raison : le lot a déjà été jugé acceptable, l'alerte demande un regard humain, pas un arrêt.

**Coût.** Seuil statique, établi sur un seul lot, sans historique multi-lots ; l'alerte n'arrive que dans les journaux, personne n'est prévenu.

## 4. Lignage et passage en production

`lignage.py` écrit à chaque exécution `artefacts/lignage.json` : commit du code, SHA-256 du lot brut, du lot propre et du modèle, statut de la validation, métriques du modèle, paramètres utilisés. Étape déclarée `always_changed` : le manifeste est toujours à jour, mais `dvc.lock` change à chaque `dvc repro`. Si on lance `dvc repro` avant de commiter, le commit enregistré est celui d'avant et le champ `modifications_non_commitees` le signale.

**Ce que nous n'avons pas fait pour passer en production :**

- **Vraies données.** Tout repose sur des relevés simulés ; les seuils (AUC, quarantaine, tolérances) ne sont pas calibrés sur l'historique SODECI.
- **Notification des alertes** (courriel, messagerie) et reprise des lignes en quarantaine par un opérateur.
- **Stockage distant DVC** : aucun remote n'est configuré, les données ne se partagent pas entre machines.
- **Registre de modèles et suivi d'expériences** (prévu au TP2 avec MLflow) ; ré-entraînement planifié.
- **Détection de dérive** entre lots mensuels (PSI ou Kolmogorov-Smirnov).
- **Tests** : un seul test automatisé existe à ce jour (`test_features.py`, absence de fuite temporelle) ; `nettoyer.py`, `surveiller.py` et `lignage.py` ne sont pas testés.
- **Orchestration et intégration continue** : le dépôt ne contient ni DAG Airflow (`dags/`) ni workflow GitHub Actions (`.github/`) ; le pipeline ne se lance qu'à la main avec `dvc repro`.
- **Analyse par commune** : `quarantaine.json` ne donne que le taux global et le décompte par motif, pas le taux par commune, et le modèle n'est pas évalué zone par zone.