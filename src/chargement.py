"""Chargement et typage des 4 tables du projet.

Les fichiers CSV sont attendus dans data/raw/ avec les noms :
    patients.csv, medicaments.csv, evenements.csv, signaux.csv
La clé commune aux 4 tables est INTERVID (une ligne = une intervention dans patients).
"""
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
DOSSIER_DONNEES = RACINE / "data" / "raw"

# Classes pharmacologiques utilisées pour regrouper les médicaments
CLASSES_MEDICAMENTS = {
    "Propofol": "Hypnotique",
    "Propofol AIVOC": "Hypnotique",
    "Étomidate": "Hypnotique",
    "Kétamine": "Hypnotique",
    "Thiopental": "Hypnotique",
    "Sufentanil": "Morphinique",
    "Rémifentanil AIVOC": "Morphinique",
    "Alfentanil": "Morphinique",
    "Rocuronium": "Curare",
    "Atracurium": "Curare",
    "Cisatracurium": "Curare",
    "Suxaméthonium": "Curare",
    "Éphédrine": "Vasopresseur",
    "Phényléphrine": "Vasopresseur",
    "Noradrénaline": "Vasopresseur",
}


def charger_patients(dossier=DOSSIER_DONNEES):
    df = pd.read_csv(dossier / "patients.csv")
    df["SEXE"] = df["SEXE"].astype("category")
    df["SPECIALITE"] = df["SPECIALITE"].astype("category")
    df["URGENCE"] = df["URGENCE"].astype(bool)
    df["IMC"] = df["POIDS"] / (df["TAILLE"] / 100) ** 2
    return df


def charger_medicaments(dossier=DOSSIER_DONNEES):
    df = pd.read_csv(dossier / "medicaments.csv", parse_dates=["HEURE_DEBUT", "HEURE_FIN"])
    df["CLASSE"] = df["NOM"].map(CLASSES_MEDICAMENTS).fillna("Autre")
    # HEURE_FIN renseignée = administration continue (AIVOC, seringue électrique)
    df["CONTINU"] = df["HEURE_FIN"].notna()
    return df


def charger_evenements(dossier=DOSSIER_DONNEES):
    return pd.read_csv(dossier / "evenements.csv", parse_dates=["HEURE2"])


def charger_signaux(dossier=DOSSIER_DONNEES):
    df = pd.read_csv(
        dossier / "signaux.csv",
        parse_dates=["HEURE_SAUVEGARDE"],
        dtype={"SIGNIFICATION": "category", "VALEUR": "float32", "INTERVID": "int64"},
    )
    return df


def heure_induction(evenements):
    """Série INTERVID -> horodatage de l'événement 'Induction' (absent pour certaines interventions)."""
    ind = evenements.loc[evenements["INTITULE"] == "Induction"]
    return ind.groupby("INTERVID")["HEURE2"].min()


def charger_tout(dossier=DOSSIER_DONNEES, signaux=True):
    tables = {
        "patients": charger_patients(dossier),
        "medicaments": charger_medicaments(dossier),
        "evenements": charger_evenements(dossier),
    }
    if signaux:
        tables["signaux"] = charger_signaux(dossier)
    return tables
