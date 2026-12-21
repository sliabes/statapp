# StatApp — Induction en anesthésie (CHU Lille)

Projet de statistiques appliquées ENSAE sur la phase d'induction anesthésique.
Les données de ce dépôt sont **simulées** ; les vraies données auront exactement le même format.

## Structure

```
data/raw/                  ← déposer ici les 4 CSV (non versionnés, cf. .gitignore)
src/chargement.py          ← lecture + typage des tables, classes de médicaments
src/stats_descriptives.py  ← script qui régénère toutes les figures et tables d'un coup
notebooks/01_stats_descriptives.ipynb  ← la même chose pas à pas, avec la démarche expliquée
outputs/figures/           ← figures générées
outputs/tables/            ← tables générées (markdown)
```

## Installation et lancement

Environnement conseillé (évite les conflits numpy 1/2 de l'Anaconda `base`) :

```bash
conda create -n statapp python=3.12 pandas numpy matplotlib jupyter -y
conda activate statapp
```

Puis, depuis la racine du dépôt :

```bash
python src/stats_descriptives.py               # régénère outputs/ (~3 s)
jupyter notebook notebooks/01_stats_descriptives.ipynb   # pour suivre la démarche
```

Le **notebook** est la version commentée : chaque graphique est précédé de *pourquoi ce graphique*, des choix faits (fenêtres, agrégation) et suivi de sa lecture. Le **script** fait exactement les mêmes calculs, sans les explications, pour régénérer les sorties rapidement.

## Format des données

Quatre tables reliées par **`INTERVID`** (identifiant d'intervention, 500 dans le jeu simulé).
Détail complet (types, % de manquants, exemples) : [`outputs/tables/format_donnees.md`](outputs/tables/format_donnees.md).

| Fichier | Grain (1 ligne =) | Lignes | Colonnes |
|---|---|---|---|
| `patients.csv` | une intervention | 500 | `INTERVID, AGE, SEXE, POIDS, TAILLE, ASA, URGENCE, SPECIALITE` |
| `medicaments.csv` | une administration | 2 249 | `INTERVID, HEURE_DEBUT, HEURE_FIN, NOM, POSOLOGIE, UNITE, CONCENTRATION, UNITE_CONCENTRATION` |
| `evenements.csv` | un événement horodaté | 2 546 | `INTERVID, HEURE2, INTITULE` |
| `signaux.csv` | une mesure de monitorage (format long) | 1 153 094 | `SIGNIFICATION, HEURE_SAUVEGARDE, VALEUR, INTERVID` |

**À savoir sur chaque table**

- **patients** — poids en kg, taille en cm (IMC calculé dans `chargement.py`), ASA de 1 à 4, `URGENCE` booléen, 7 spécialités.
- **medicaments** — 15 molécules. `HEURE_FIN` n'est renseignée que pour les administrations continues
  (Propofol / Rémifentanil AIVOC en µg/mL ou ng/mL de cible, Noradrénaline en mg/h) ; les bolus n'ont qu'une `HEURE_DEBUT`.
  L'unité de `POSOLOGIE` dépend donc de la molécule et du mode — **ne jamais sommer des posologies sans filtrer sur `UNITE`**.
- **evenements** — 7 intitulés : `Entrée en salle` et `Passage en ventilation mécanique` (toujours présents),
  `Induction` (485/500 : **15 interventions sans horodatage d'induction**), `Connexion au respirateur`, `Intubation trachéale`,
  `Pose masque laryngé`, `Pose cathéter artériel`.
- **signaux** — format long : une ligne par (signal, instant). 17 signaux, pas de 15 s sauf la pression non invasive (~5 min).
  Couverture par signal : [`outputs/tables/couverture_signaux.md`](outputs/tables/couverture_signaux.md).
  - Toujours présents : FC, SpO2, PA non invasive, paramètres ventilatoires (EtCO2, FR, PEP, pression crête, volumes courants).
  - Partiels : PA invasive (24 % des interventions, celles avec cathéter artériel), BIS (27 %), Entropie (8 %).

## Premières statistiques descriptives

1. **Profil des patients** — `outputs/tables/table1_patients.md`, `fig1_patients.png`.
   Âge médian 57 ans [45–68], 52 % de femmes, IMC médian 26,8, 38 % ASA ≥ 3, 14 % d'urgences ; digestif et orthopédie = la moitié des cas.
2. **Médicaments autour de l'induction** — `fig2_medicaments.png`.
   Fenêtre de −10 à +5 min autour de l'événement `Induction`. Propofol en bolus dans 50 % des inductions, sufentanil dans 57 %, rocuronium dans 32 %.
   Au moins un vasopresseur dans les 20 min suivant l'induction dans 34 % des cas.
3. **Hémodynamique autour de l'induction** — `fig3_hemodynamique.png`.
   PAM (invasive si disponible, sinon non invasive) et FC de −10 à +20 min : la PAM médiane passe d'environ 93 à 78 mmHg.
   Minimum post-induction vs moyenne pré-induction : baisse médiane de 20 %, baisse > 30 % dans 11 % des interventions.

![Profil patients](outputs/figures/fig1_patients.png)
![Médicaments](outputs/figures/fig2_medicaments.png)
![Hémodynamique](outputs/figures/fig3_hemodynamique.png)

## Préparation des données : ce qui est fait (et pas fait)

**Aucune ligne n'est supprimée ni corrigée à ce stade.** La préparation se limite à des choix de construction :

| Choix | Ce qu'on fait | Pourquoi |
|---|---|---|
| Typage | dates → `datetime`, IMC = poids / taille² | calculer des délais et une variable clinique standard |
| Classes de médicaments | 15 molécules → hypnotique / morphinique / curare / vasopresseur | lire le protocole par rôle pharmacologique |
| Temps relatif | minutes depuis l'événement `Induction` | aligner toutes les interventions sur un même t = 0 |
| Fenêtre d'induction | médicaments entre −10 et +5 min | les curares et morphiniques sont réinjectés pendant l'entretien |
| Fenêtre post-induction | vasopresseurs entre 0 et +20 min | indicateur indirect d'hypotension |
| PAM | invasive si disponible, sinon non invasive (jamais les deux pour un patient) | l'invasive est continue et plus fiable |
| Agrégation | médiane par intervention et par minute, puis médiane + IQR entre interventions | chaque patient pèse pareil ; robuste aux artefacts |

## Points de vigilance repérés (à traiter avant modélisation)

- **Artefacts de PA invasive** : valeurs à 0 et jusqu'à 300 mmHg (flush / mise à zéro de la ligne artérielle) → filtre de plausibilité à définir.
- **Zéros ventilatoires** (EtCO2, FR, volumes à 0) avant la connexion au respirateur : ce sont des absences de mesure, pas des vraies valeurs.
- **Fenêtres temporelles** : les curares et morphiniques sont réinjectés pendant l'intervention ; c'est la fenêtre autour de
  `Induction` qui distingue l'induction de l'entretien. Les bornes choisies (−10/+5 min) sont un choix à discuter.
- **15 interventions sans événement `Induction`** : à exclure ou à dater autrement (premier hypnotique ? intubation ?).
