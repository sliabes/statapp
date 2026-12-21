"""Premières statistiques descriptives sur les données d'induction.

Usage (depuis la racine du dépôt) :
    python src/stats_descriptives.py

Produit dans outputs/ :
    tables/format_donnees.md        -> dictionnaire des 4 tables (lignes, colonnes, types, manquants)
    tables/table1_patients.md       -> caractéristiques des patients (stat 1)
    tables/couverture_signaux.md    -> quels signaux, pour quelle part des interventions, à quel pas
    figures/fig1_patients.png       -> stat 1 : profil des patients
    figures/fig2_medicaments.png    -> stat 2 : médicaments administrés autour de l'induction
    figures/fig3_hemodynamique.png  -> stat 3 : PAM et FC de -10 à +20 min autour de l'induction
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chargement import RACINE, charger_tout, heure_induction  # noqa: E402

SORTIES = RACINE / "outputs"
FIG = SORTIES / "figures"
TAB = SORTIES / "tables"

# Palette catégorielle (ordre fixe) et encres de texte
SERIE = ["#257de0", "#f47230", "#00b894", "#f2a600"]
TEXTE, TEXTE_2, GRILLE = "#191919", "#666666", "#e6e6e6"
CLASSES_ORDRE = ["Hypnotique", "Morphinique", "Curare", "Vasopresseur"]

# Fenêtres temporelles (minutes relatives à l'événement "Induction")
FENETRE_INDUCTION = (-10, 5)   # médicaments considérés comme "d'induction"
FENETRE_POST = (0, 20)         # vasopresseurs après induction
FENETRE_COURBES = (-10, 20)    # trajectoires hémodynamiques

plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": TEXTE_2, "axes.labelcolor": TEXTE,
    "xtick.color": TEXTE_2, "ytick.color": TEXTE_2, "text.color": TEXTE,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRILLE, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "figure.dpi": 150, "savefig.bbox": "tight",
})


def en_markdown(df, index=True):
    """Petit export markdown sans dépendance (évite tabulate)."""
    d = df.reset_index() if index else df
    cols = [str(c) for c in d.columns]
    lignes = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in d.iterrows():
        lignes.append("| " + " | ".join("" if pd.isna(v) else str(v) for v in r) + " |")
    return "\n".join(lignes) + "\n"


# ---------------------------------------------------------------- format des données
def format_donnees(tables):
    blocs = ["# Format des données\n"]
    for nom, df in tables.items():
        brut = df.drop(columns=[c for c in ("IMC", "CLASSE", "CONTINU") if c in df.columns])
        resume = pd.DataFrame({
            "colonne": brut.columns,
            "type": brut.dtypes.astype(str),
            "manquants (%)": (brut.isna().mean() * 100).round(1),
            "exemple": brut.iloc[0].astype(str),
        })
        blocs.append(f"## {nom}.csv\n\n{len(df):,} lignes · "
                     f"{df['INTERVID'].nunique()} interventions\n\n{en_markdown(resume, index=False)}")
    (TAB / "format_donnees.md").write_text("\n".join(blocs), encoding="utf-8")


# ---------------------------------------------------------------- stat 1 : patients
def stat_patients(pat):
    def q(s):
        return f"{s.median():.0f} [{s.quantile(.25):.0f}–{s.quantile(.75):.0f}]"

    def pct(mask):
        return f"{mask.sum()} ({mask.mean() * 100:.0f} %)"

    lignes = [
        ("N interventions", str(len(pat))),
        ("Âge (ans), médiane [IQR]", q(pat.AGE)),
        ("Femmes", pct(pat.SEXE == "F")),
        ("IMC (kg/m²), médiane [IQR]", f"{pat.IMC.median():.1f} [{pat.IMC.quantile(.25):.1f}–{pat.IMC.quantile(.75):.1f}]"),
        ("IMC ≥ 30", pct(pat.IMC >= 30)),
        ("Urgence", pct(pat.URGENCE)),
    ]
    lignes += [(f"ASA {k}", pct(pat.ASA == k)) for k in sorted(pat.ASA.unique())]
    lignes += [(f"Spécialité : {k}", pct(pat.SPECIALITE == k))
               for k in pat.SPECIALITE.value_counts().index]
    t1 = pd.DataFrame(lignes, columns=["Variable", "Valeur"])
    (TAB / "table1_patients.md").write_text("# Table 1 — Patients\n\n" + en_markdown(t1, index=False),
                                            encoding="utf-8")

    fig, ax = plt.subplots(1, 3, figsize=(14, 4.2), layout="constrained",
                           gridspec_kw={"width_ratios": [1, 0.8, 1.2]})
    ax[0].hist(pat.AGE, bins=range(15, 100, 5), color=SERIE[0], edgecolor="white", linewidth=1.5)
    ax[0].set(title="Âge", xlabel="années", ylabel="interventions")

    asa = pat.ASA.value_counts().sort_index()
    ax[1].bar(asa.index.astype(str), asa.values, color=SERIE[0], width=0.6)
    for x, v in zip(asa.index.astype(str), asa.values):
        ax[1].text(x, v, f"{v / len(pat):.0%}", ha="center", va="bottom", color=TEXTE_2)
    ax[1].set(title="Score ASA", xlabel="classe ASA")

    spe = pat.SPECIALITE.value_counts().sort_values()
    urg = pat[pat.URGENCE].SPECIALITE.value_counts().reindex(spe.index).fillna(0)
    ax[2].barh(spe.index, spe.values - urg.values, color=SERIE[0], height=0.6, label="Programmé",
               edgecolor="white", linewidth=1)
    ax[2].barh(spe.index, urg.values, left=spe.values - urg.values, color=SERIE[1], height=0.6, label="Urgence",
               edgecolor="white", linewidth=1)
    ax[2].set(title="Spécialité chirurgicale", xlabel="interventions")
    ax[2].grid(axis="y", visible=False)
    ax[2].legend(frameon=False, loc="lower right")
    fig.suptitle(f"Profil des {len(pat)} interventions", x=0.01, ha="left", fontweight="bold")
    fig.savefig(FIG / "fig1_patients.png")
    plt.close(fig)
    return t1


# ---------------------------------------------------------------- stat 2 : médicaments
def stat_medicaments(med, ind, n_interv):
    med = med.copy()
    med["t"] = (med.HEURE_DEBUT - med.INTERVID.map(ind)).dt.total_seconds() / 60
    fen = med[med.t.between(*FENETRE_INDUCTION)]
    n_ind = ind.size

    part = (fen.groupby(["CLASSE", "NOM"]).INTERVID.nunique() / n_ind * 100).rename("pct").reset_index()
    part = part[part.CLASSE != "Vasopresseur"]
    part["ordre"] = part.CLASSE.map({c: i for i, c in enumerate(CLASSES_ORDRE)})
    part = part.sort_values(["ordre", "pct"], ascending=[False, True])

    post = med[med.t.between(*FENETRE_POST) & (med.CLASSE == "Vasopresseur")]
    vaso = (post.groupby("NOM").INTERVID.nunique() / n_ind * 100).sort_values()
    vaso_tout = post.INTERVID.nunique() / n_ind * 100

    fig, ax = plt.subplots(1, 2, figsize=(12, 4.6), gridspec_kw={"width_ratios": [1.4, 1]})
    couleurs = [SERIE[CLASSES_ORDRE.index(c)] for c in part.CLASSE]
    ax[0].barh(part.NOM, part.pct, color=couleurs, height=0.65)
    for y, v in enumerate(part.pct):
        ax[0].text(v + 1, y, f"{v:.0f} %", va="center", color=TEXTE_2, fontsize=9)
    ax[0].set(xlabel="% des interventions avec induction", xlim=(0, 110),
              title=f"Agents d'induction (de {FENETRE_INDUCTION[0]} à +{FENETRE_INDUCTION[1]} min)")
    ax[0].grid(axis="y", visible=False)
    ax[0].legend(handles=[Patch(color=SERIE[i], label=c) for i, c in enumerate(CLASSES_ORDRE[:3])],
                 frameon=False, loc="lower right")

    ax[1].barh(vaso.index, vaso.values, color=SERIE[3], height=0.5)
    for y, v in enumerate(vaso.values):
        ax[1].text(v + 0.5, y, f"{v:.0f} %", va="center", color=TEXTE_2, fontsize=9)
    ax[1].set(xlabel="% des interventions avec induction", xlim=(0, max(vaso.max() * 1.3, 10)),
              title=f"Vasopresseurs dans les {FENETRE_POST[1]} min post-induction\n"
                    f"(au moins un : {vaso_tout:.0f} %)")
    ax[1].grid(axis="y", visible=False)
    fig.suptitle(f"Médicaments autour de l'induction — {n_ind} interventions sur {n_interv} "
                 f"ont un événement « Induction »", x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIG / "fig2_medicaments.png")
    plt.close(fig)
    return part, vaso_tout


# ---------------------------------------------------------------- stat 3 : signaux
def couverture_signaux(sig, n_interv):
    sig = sig.sort_values(["INTERVID", "SIGNIFICATION", "HEURE_SAUVEGARDE"])
    pas = sig.groupby(["INTERVID", "SIGNIFICATION"], observed=True).HEURE_SAUVEGARDE.diff().dt.total_seconds()
    cov = pd.DataFrame({
        "interventions (%)": (sig.groupby("SIGNIFICATION", observed=True).INTERVID.nunique() / n_interv * 100).round(0),
        "pas médian (s)": pas.groupby(sig.SIGNIFICATION, observed=True).median(),
        "médiane": sig.groupby("SIGNIFICATION", observed=True).VALEUR.median(),
        "min": sig.groupby("SIGNIFICATION", observed=True).VALEUR.min(),
        "max": sig.groupby("SIGNIFICATION", observed=True).VALEUR.max(),
    }).sort_values("interventions (%)", ascending=False)
    (TAB / "couverture_signaux.md").write_text("# Couverture des signaux\n\n" + en_markdown(cov),
                                               encoding="utf-8")
    return cov


def trajectoires(sig, ind):
    s = sig[sig.INTERVID.isin(ind.index)].copy()
    s["t"] = (s.HEURE_SAUVEGARDE - s.INTERVID.map(ind)).dt.total_seconds() / 60
    s = s[s.t.between(*FENETRE_COURBES)]
    s["minute"] = np.floor(s.t).astype(int)

    # PAM : invasive si disponible pour l'intervention, sinon non invasive
    a_invasive = set(s.loc[s.SIGNIFICATION == "PAM invasive", "INTERVID"])
    pam = s[((s.SIGNIFICATION == "PAM invasive") & s.INTERVID.isin(a_invasive))
            | ((s.SIGNIFICATION == "PAM non invasive") & ~s.INTERVID.isin(a_invasive))]
    fc = s[s.SIGNIFICATION == "FC"]

    fig, ax = plt.subplots(1, 2, figsize=(12, 4), sharex=True)
    for a, d, nom, unite, coul in [(ax[0], pam, "PAM", "mmHg", SERIE[0]), (ax[1], fc, "FC", "bpm", SERIE[1])]:
        # médiane par intervention et par minute, puis distribution entre interventions
        par_interv = d.groupby(["INTERVID", "minute"]).VALEUR.median().reset_index()
        g = par_interv.groupby("minute").VALEUR
        q = pd.DataFrame({"q25": g.quantile(.25), "med": g.median(), "q75": g.quantile(.75), "n": g.size()})
        a.fill_between(q.index, q.q25, q.q75, color=coul, alpha=0.18, linewidth=0, label="IQR")
        a.plot(q.index, q.med, color=coul, linewidth=2, label="médiane")
        a.axvline(0, color=TEXTE_2, linewidth=1, linestyle="--")
        a.text(0.3, a.get_ylim()[1], "induction", color=TEXTE_2, va="top", fontsize=9)
        a.set(title=f"{nom} ({unite}) — {d.INTERVID.nunique()} interventions",
              xlabel="minutes depuis l'induction", ylabel=unite)
        a.legend(frameon=False, loc="lower left")
    fig.suptitle("Hémodynamique autour de l'induction (médiane des interventions, minute par minute)",
                 x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIG / "fig3_hemodynamique.png")
    plt.close(fig)

    # chiffre résumé : baisse de PAM (min post-induction vs moyenne pré-induction)
    pre = pam[pam.t < 0].groupby("INTERVID").VALEUR.mean()
    post_min = pam[pam.t >= 0].groupby("INTERVID").VALEUR.min()
    baisse = ((post_min - pre) / pre * 100).dropna()
    return baisse


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)
    tables = charger_tout()
    pat, med, evt, sig = (tables[k] for k in ("patients", "medicaments", "evenements", "signaux"))
    ind = heure_induction(evt)

    format_donnees(tables)
    stat_patients(pat)
    _, vaso = stat_medicaments(med, ind, len(pat))
    cov = couverture_signaux(sig, len(pat))
    baisse = trajectoires(sig, ind)

    print(f"Interventions : {len(pat)} | avec événement Induction : {ind.size}")
    print(f"Vasopresseur dans les 20 min post-induction : {vaso:.0f} %")
    print(f"Variation de PAM (min post / moyenne pré) : médiane {baisse.median():.0f} %, "
          f"baisse > 30 % chez {(baisse < -30).mean() * 100:.0f} % des interventions (n={baisse.size})")
    print(cov.to_string())


if __name__ == "__main__":
    main()
