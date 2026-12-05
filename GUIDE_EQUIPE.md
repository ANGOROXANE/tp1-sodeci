GUIDE DE L’ÉQUIPE — TP1 SODECI

1. Objectif de ce guide

Ce document présente les instructions pratiques pour récupérer, installer et utiliser le projet TP1 SODECI.

Important : une première partie du travail a déjà été réalisée. Il est donc demandé aux membres de récupérer le projet existant et de poursuivre le travail à partir de son état actuel, sans recommencer les étapes déjà effectuées.

Le fichier LISEZMOI.md fourni par l’enseignant est conservé intégralement. Ce guide vient le compléter.

2. Dépôt GitHub du projet

Le code source du projet est disponible ici :

https://github.com/ANGOROXANE/tp1-sodeci

Chaque membre doit récupérer ce dépôt sur son ordinateur avant de commencer son travail.

3. Prérequis

Les outils nécessaires sont :
	•	Git
	•	Python 3.11
	•	Visual Studio Code (recommandé)

4. Récupération du projet

Ouvrir PowerShell ou le terminal de VS Code, puis exécuter les commandes suivantes :
git clone https://github.com/ANGOROXANE/tp1-sodeci.git
cd tp1-sodeci

5. Préparation de l’environnement

Créer un environnement virtuel :
python -m venv .venv

Activer l'environnement
.venv\Scripts\Activate.ps1

Installer les dépendances:
python -m pip install -r requirements.txt

6. Exécution du pipeline

Une fois l’environnement préparé, exécuter :
dvc repro

Cette commande permet de reconstruire les données et d’exécuter les différentes étapes du pipeline selon les dépendances définies dans dvc.yaml.

Les étapes actuellement intégrées sont :
	1.	Génération des données.
	2.	Validation des données.
	3.	Nettoyage et mise en quarantaine.
	4.	Création des variables (features).

7. Tests

Pour exécuter les tests automatisés :
python -m pytest -v

