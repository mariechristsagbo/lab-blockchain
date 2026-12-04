"""Lab S1 — tests (FOURNIS). Lancez : python -m pytest -q   (ou -m socle / approfondissement / defi)"""
import pytest

from simulateur import (approx_forks, chercher_forks, nakamoto, proba_eclipse, proba_eclipse_theorique, rosenfeld,
                        seuil_retention, simuler_course, simuler_forks, simuler_retention, retention_theorique)


@pytest.mark.socle
@pytest.mark.parametrize("d,T,attendu", [(2, 15, 0.125), (10, 60, 0.154), (30, 600, 0.049)])
def test_approximation_des_forks(d, T, attendu):
    assert approx_forks(d, T) == pytest.approx(attendu, abs=5e-4)


@pytest.mark.socle
def test_simulation_des_forks_proche_de_l_approximation():
    assert simuler_forks(10, 60, n_blocs=5000) == pytest.approx(approx_forks(10, 60), abs=0.03)


@pytest.mark.socle
@pytest.mark.parametrize("q,z,attendu", [(0.10, 1, 0.2046), (0.25, 3, 0.1961), (0.30, 6, 0.1321), (0.45, 10, 0.6854)])
def test_formule_de_nakamoto(q, z, attendu):
    assert nakamoto(q, z) == pytest.approx(attendu, abs=1e-4)


@pytest.mark.socle
def test_course_simulee_proche_de_la_valeur_exacte():
    assert simuler_course(0.25, 3, essais=8000) == pytest.approx(rosenfeld(0.25, 3), abs=0.02)


@pytest.mark.socle
@pytest.mark.parametrize("n,b,fork", [(4, 1, False), (4, 2, True), (6, 2, True), (7, 2, False), (7, 3, True)])
def test_recherche_exhaustive_pbft(n, b, fork):
    essais, forks, _ = chercher_forks(n, b)
    assert essais == 2 ** (n - b)
    assert (forks > 0) is fork


@pytest.mark.approfondissement
@pytest.mark.parametrize("gamma", [0.0, 0.5])
def test_retention_suit_la_theorie(gamma):
    for alpha in (0.2, 0.35):
        assert simuler_retention(alpha, gamma, 150_000) == pytest.approx(retention_theorique(alpha, gamma), abs=0.015)


@pytest.mark.approfondissement
def test_seuils_de_retention():
    assert seuil_retention(0) == pytest.approx(1 / 3)
    assert seuil_retention(0.5) == pytest.approx(1 / 4)


@pytest.mark.defi
def test_eclipse_suit_la_theorie_et_les_ancres_protegent():
    assert proba_eclipse(50, 200, 8, essais=400) == pytest.approx(proba_eclipse_theorique(50, 200, 8), abs=0.05)
    assert proba_eclipse(50, 200, 8, ancres=2, essais=100) == 0
