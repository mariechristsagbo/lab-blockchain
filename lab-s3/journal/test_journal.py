"""Lab S3, partie 2 — tests du vérificateur (FOURNIS). Lancez : python -m pytest -q test_journal.py
Les tests sont marqués par palier : python -m pytest -q -m socle (puis approfondissement, defi)."""
import json
from pathlib import Path

import pytest

from verifier import empreinte_feuille, temoin, verifier_coherence, verifier_inclusion

V = json.loads((Path(__file__).parent / "vecteurs.json").read_text(encoding="utf-8"))
R = V["racines"]
INC = V["inclusion_acte_5_taille_7"]


@pytest.mark.socle
def test_empreinte_feuille():
    assert empreinte_feuille(b"acte-5") == V["feuille_acte_5"]


@pytest.mark.socle
def test_inclusion_valide():
    assert verifier_inclusion(INC["index"], INC["taille"], V["feuille_acte_5"], INC["chemin"], R["7"])


@pytest.mark.socle
def test_inclusion_refuse_une_autre_feuille():
    assert not verifier_inclusion(4, 7, empreinte_feuille(b"acte-6"), INC["chemin"], R["7"])


@pytest.mark.socle
def test_inclusion_refuse_un_chemin_incomplet():
    assert not verifier_inclusion(4, 7, V["feuille_acte_5"], INC["chemin"][:-1], R["7"])


@pytest.mark.socle
def test_inclusion_refuse_un_mauvais_index():
    assert not verifier_inclusion(5, 7, V["feuille_acte_5"], INC["chemin"], R["7"])


@pytest.mark.approfondissement
def test_coherence_4_vers_7():
    assert verifier_coherence(4, 7, R["4"], R["7"], V["coherence_4_7"])


@pytest.mark.approfondissement
def test_coherence_6_vers_7():
    assert verifier_coherence(6, 7, R["6"], R["7"], V["coherence_6_7"])


@pytest.mark.approfondissement
def test_coherence_refuse_une_ancienne_racine_fausse():
    assert not verifier_coherence(6, 7, R["4"], R["7"], V["coherence_6_7"])


@pytest.mark.approfondissement
def test_coherence_refuse_une_preuve_incomplete():
    assert not verifier_coherence(6, 7, R["6"], R["7"], V["coherence_6_7"][:-1])


@pytest.mark.defi
def test_journal_a_deux_visages():
    d = V["defi"]
    diag = temoin({"A": tuple(d["tete_A"]), "B": tuple(d["tete_B"])}, tuple(d["nouvelle"]),
                  {"A": d["coherence_7_8"], "B": d["coherence_7_8"]})
    assert diag["duplicite"] is True
    assert diag["coherence"] == {"A": True, "B": False}
