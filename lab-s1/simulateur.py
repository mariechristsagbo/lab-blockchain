"""Lab S1 — simulateur d'attaques de consensus (SQUELETTE À COMPLÉTER).

Trois modèles, sur un registre SANS AUCUNE VALEUR MONÉTAIRE :
  1. un registre ouvert à preuve de travail (forks, réécriture d'historique, rétention de blocs) ;
  2. une grappe PBFT simplifiée (module pbft.py, le simulateur du tronc commun) ;
  3. un graphe pair-à-pair (Sybil et eclipse).
"""
import math
import random

import networkx as nx
import simpy

from pbft import quorum_bft, simuler_bft


# =========================================================== 1. forks
def approx_forks(d: float, T: float) -> float:
    """Probabilité qu'un autre bloc soit trouvé pendant la propagation d'un bloc : 1 − e^(−d/T)."""
    # À COMPLÉTER
    raise NotImplementedError("approx_forks : à compléter")


def simuler_forks(d: float, T: float, n_blocs: int = 10_000, n_producteurs: int = 20, graine: int = 0) -> float:
    """Simulation à événements discrets (simpy) : des producteurs trouvent des blocs au hasard,
    au rythme global de 1 bloc toutes les T secondes ; un bloc met d secondes à atteindre les autres.
    Un fork survient quand un producteur trouve un bloc alors que le précédent ne lui est pas encore parvenu."""
    rng = random.Random(graine)
    env = simpy.Environment()
    etat = {"dernier": -math.inf, "auteur": None, "blocs": 0, "forks": 0}

    def producteur(nom):
        while etat["blocs"] < n_blocs:
            yield env.timeout(rng.expovariate(1 / (T * n_producteurs)))
            if etat["blocs"] >= n_blocs:
                return
            # le dernier bloc, trouvé par un autre, n'est pas encore arrivé chez moi : je produis sur l'ancien
            if etat["auteur"] != nom and env.now - etat["dernier"] < d:
                etat["forks"] += 1
            etat["dernier"], etat["auteur"] = env.now, nom
            etat["blocs"] += 1

    for p in range(n_producteurs):
        env.process(producteur(p))
    env.run()
    return etat["forks"] / etat["blocs"]


# ========================================= 2. réécriture d'historique (la course)
def ruine(q: float, z: int) -> float:
    """Ruine du joueur : probabilité de rattraper un retard de z blocs avec une part q de la puissance."""
    p = 1 - q
    return 1.0 if q >= p else (q / p) ** z


def nakamoto(q: float, z: int) -> float:
    """Formule de Nakamoto (2008, §11) : tient compte de l'avance prise pendant les z confirmations."""
    # À COMPLÉTER
    raise NotImplementedError("nakamoto : à compléter")


def rosenfeld(q: float, z: int) -> float:
    """Valeur exacte (Rosenfeld, 2014) : la progression de l'attaquant pendant les z confirmations
    suit une loi binomiale négative, et non une loi de Poisson comme dans l'approximation de Nakamoto."""
    p = 1 - q
    if q >= p or z == 0:
        return 1.0
    return 1 - sum(math.comb(m + z - 1, m) * (p ** z * q ** m - p ** m * q ** z) for m in range(z + 1))


def simuler_course(q: float, z: int, essais: int = 20_000, graine: int = 0, abandon: int = 60) -> float:
    """Simule la course : l'attaquant mine en secret pendant que les honnêtes ajoutent z blocs,
    puis continue jusqu'à rattraper (succès) ou à prendre `abandon` blocs de retard (échec)."""
    # À COMPLÉTER
    raise NotImplementedError("simuler_course : à compléter")


# ============================================================ 3. PBFT
def chercher_forks(n: int, nb_byzantins: int) -> tuple:
    """Essaie toutes les répartitions de deux blocs entre honnêtes par un leader byzantin.
    Renvoie (nombre d'essais, nombre de forks, un exemple de répartition qui produit un fork)."""
    # À COMPLÉTER
    raise NotImplementedError("chercher_forks : à compléter")


# ===================================== approfondissement : la rétention de blocs
def retention_theorique(alpha: float, gamma: float) -> float:
    """Part des blocs obtenue par la stratégie de rétention (Eyal et Sirer, 2014, formule de la section 4)."""
    a, g = alpha, gamma
    return (a * (1 - a) ** 2 * (4 * a + g * (1 - 2 * a)) - a ** 3) / (1 - a * (1 + (2 - a) * a))


def seuil_retention(gamma: float) -> float:
    return (1 - gamma) / (3 - 2 * gamma)


def simuler_retention(alpha: float, gamma: float, n_evenements: int = 300_000, graine: int = 0) -> float:
    """Machine à états d'Eyal et Sirer. `prive` = avance de la branche secrète ; `egalite` = deux branches publiques
    de même longueur, l'une à l'attaquant. Renvoie la part des blocs de la chaîne finale gagnés par l'attaquant."""
    # À COMPLÉTER
    raise NotImplementedError("simuler_retention : à compléter")


# ================================================== défi : Sybil et eclipse
def graphe_p2p(n_honnetes: int, k_sybil: int, sortantes: int, ancres: int = 0, graine: int = 0):
    """Construit un graphe orienté : chaque nœud honnête ouvre `sortantes` connexions vers des adresses
    tirées dans sa table. L'attaquant a inondé les tables de ses k adresses Sybil.
    La victime (nœud 0) réserve `ancres` connexions à des pairs honnêtes connus d'avance."""
    rng = random.Random(graine)
    g = nx.DiGraph()
    honnetes = [f"h{i}" for i in range(n_honnetes)]
    sybils = [f"s{i}" for i in range(k_sybil)]
    g.add_nodes_from(honnetes, sybil=False)
    g.add_nodes_from(sybils, sybil=True)
    for x in honnetes:
        table = [a for a in honnetes + sybils if a != x]
        reservees = rng.sample([h for h in honnetes if h != x], ancres) if (x == "h0" and ancres) else []
        libres = rng.sample([a for a in table if a not in reservees], sortantes - len(reservees))
        g.add_edges_from((x, y) for y in reservees + libres)
    return g


def est_eclipsee(g, victime: str = "h0") -> bool:
    # À COMPLÉTER
    raise NotImplementedError("est_eclipsee : à compléter")


def proba_eclipse(n_honnetes: int, k_sybil: int, sortantes: int, ancres: int = 0, essais: int = 2000,
                  graine: int = 0) -> float:
    return sum(est_eclipsee(graphe_p2p(n_honnetes, k_sybil, sortantes, ancres, graine + e))
               for e in range(essais)) / essais


def proba_eclipse_theorique(n_honnetes: int, k_sybil: int, sortantes: int) -> float:
    """Toutes les connexions libres tombent sur des adresses Sybil (tirage sans remise)."""
    # À COMPLÉTER
    raise NotImplementedError("proba_eclipse_theorique : à compléter")
