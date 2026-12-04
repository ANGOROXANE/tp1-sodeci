# TP1 — Fichier de départ

Ce dossier contient **uniquement ce que vous n'avez pas à écrire** :

- `src/commun.py` — la plomberie : lecture de `params.yaml`, empreintes, écriture JSON.
  À lire attentivement : tous vos modules l'importeront.
- `src/generer.py` — le simulateur de relevés SODECI. Il est déjà paramétré
  et déterministe ; vous n'avez pas à le modifier.
- `requirements.txt` — les versions figées, à ne pas changer.
- `.gitignore`

## Ce que vous écrivez vous-même

| Fichier | Étape du guide |
|---|---|
| `params.yaml` | 1 |
| `dvc.yaml` | 2, 3, 5 |
| `src/valider.py` | 3 |
| `src/nettoyer.py` | 5 |

## Démarrage

```bash
conda create -n tp1-sodeci python=3.12 -y
conda activate tp1-sodeci
pip install -r requirements.txt
git init
dvc init
```

`src/generer.py` ne tournera qu'une fois `params.yaml` écrit : c'est l'étape 1
du guide.

Dr. N'Golo Konaté — UFHB, UFR MI.
