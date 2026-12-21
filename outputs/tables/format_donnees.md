# Format des données

## patients.csv

500 lignes · 500 interventions

| colonne | type | manquants (%) | exemple |
|---|---|---|---|
| INTERVID | int64 | 0.0 | 101621 |
| AGE | int64 | 0.0 | 33 |
| SEXE | category | 0.0 | F |
| POIDS | int64 | 0.0 | 84 |
| TAILLE | int64 | 0.0 | 165 |
| ASA | int64 | 0.0 | 1 |
| URGENCE | bool | 0.0 | False |
| SPECIALITE | category | 0.0 | Orthopédie |

## medicaments.csv

2,249 lignes · 500 interventions

| colonne | type | manquants (%) | exemple |
|---|---|---|---|
| INTERVID | int64 | 0.0 | 101621 |
| HEURE_DEBUT | datetime64[us] | 0.0 | 2025-12-22 09:24:00 |
| HEURE_FIN | datetime64[us] | 89.5 |  |
| NOM | str | 0.0 | Sufentanil |
| POSOLOGIE | float64 | 0.0 | 25.0 |
| UNITE | str | 0.0 | µg |
| CONCENTRATION | float64 | 4.9 |  |
| UNITE_CONCENTRATION | str | 4.9 |  |

## evenements.csv

2,546 lignes · 500 interventions

| colonne | type | manquants (%) | exemple |
|---|---|---|---|
| INTERVID | int64 | 0.0 | 101621 |
| HEURE2 | datetime64[us] | 0.0 | 2025-12-22 08:51:00 |
| INTITULE | str | 0.0 | Entrée en salle |

## signaux.csv

1,153,094 lignes · 500 interventions

| colonne | type | manquants (%) | exemple |
|---|---|---|---|
| SIGNIFICATION | category | 0.0 | FC |
| HEURE_SAUVEGARDE | datetime64[us] | 0.0 | 2025-12-22 08:52:15 |
| VALEUR | float32 | 0.0 | 78.0 |
| INTERVID | int64 | 0.0 | 101621 |
