"""
Simulateur de consensus — séance TC3, « Prédire puis observer »
Cours « Introduction et sécurité de la blockchain », ESGIS — tronc commun.

MODÈLE VOLONTAIREMENT SIMPLIFIÉ, à présenter comme tel aux étudiants :
- un seul tour de décision, sur un seul bloc ;
- les phases de PBFT (pré-préparation, préparation, validation) sont réduites à
  une seule phase de vote : un nœud valide un bloc dès qu'il voit un QUORUM de
  votes pour ce bloc. Cela suffit pour montrer l'idée centrale du chapitre 6 :
  l'intersection des quorums ;
- une partition coupe le réseau en îlots : un message ne circule qu'à
  l'intérieur d'un îlot ;
- un nœud byzantin fait le pire : s'il est leader, il propose des blocs
  DIFFÉRENTS à des nœuds différents (équivocation) ; s'il vote, il vote pour
  TOUS les blocs qu'il voit passer.

Utilisation :
    python simulateur_consensus.py              -> joue les scénarios 1 à 6 avec pause
    python simulateur_consensus.py 3            -> joue seulement le scénario 3
    python simulateur_consensus.py --sans-pause -> enchaîne sans attendre
Dans un notebook : from simulateur_consensus import jouer ; jouer(3, pause=False)
"""

import sys
from math import ceil


def quorum_bft(n: int) -> tuple[int, int]:
    """Pour n nœuds BFT : nombre f de nœuds byzantins tolérés, et taille du quorum.
    Le quorum q vérifie 2q - n >= f + 1 (deux quorums ont au moins un honnête en commun)."""
    f = (n - 1) // 3
    q = ceil((n + f + 1) / 2)
    return f, q


def quorum_raft(n: int) -> int:
    return n // 2 + 1


def ilot_de(noeud: int, partitions) -> set:
    for ilot in partitions:
        if noeud in ilot:
            return set(ilot)
    raise ValueError(f"nœud {noeud} absent des partitions")


def simuler_bft(n, byzantins=(), leader=1, partitions=None, equivocation=None):
    """Simule un tour de consensus BFT simplifié.
    - partitions : liste d'îlots (ensembles de numéros de nœuds) ; None = réseau entier ;
    - equivocation : dict {nœud honnête: bloc reçu} si le leader est byzantin.
    Renvoie un dict de résultats."""
    noeuds = list(range(1, n + 1))
    byz = set(byzantins)
    partitions = partitions or [set(noeuds)]
    f, q = quorum_bft(n)
    honnetes = [x for x in noeuds if x not in byz]

    # 1. Proposition : qui reçoit quel bloc ?
    recu = {}
    for x in honnetes:
        if x not in ilot_de(leader, partitions):
            continue                                   # le message du leader n'arrive pas
        if leader in byz:
            recu[x] = (equivocation or {}).get(x, "A")
        else:
            recu[x] = "A"

    # 2. Votes : un honnête vote pour le bloc reçu, et l'envoie à tout son îlot.
    #    Un byzantin vote pour TOUS les blocs : à chaque nœud honnête, il envoie
    #    un vote pour le bloc que ce nœud a reçu (c'est la pire stratégie).
    blocs = sorted(set(recu.values()))
    votes_honnetes = {b: {x for x, bx in recu.items() if bx == b} for b in blocs}

    # 3. Décision : un honnête ne valide QUE le bloc qu'il a reçu, s'il voit un
    #    quorum de votes pour ce bloc dans son îlot (honnêtes + byzantins).
    decisions = {}
    for x, b in recu.items():
        visibles = ilot_de(x, partitions)
        total = len(votes_honnetes[b] & visibles) + len(byz & visibles)
        if total >= q:
            decisions[x] = b
    votes = {b: votes_honnetes[b] | byz for b in blocs}
    blocs_valides = set(decisions.values())
    return {"n": n, "f": f, "q": q, "byz": byz, "recu": recu, "votes": votes,
            "decisions": decisions, "honnetes": honnetes,
            "fork": len(blocs_valides) > 1, "blocage": len(blocs_valides) == 0,
            "partitions": partitions}


def simuler_raft(n, partitions=None, leader_malveillant=False):
    noeuds = set(range(1, n + 1))
    partitions = partitions or [noeuds]
    q = quorum_raft(n)
    resultat = []
    for ilot in partitions:
        if len(ilot) >= q:
            bloc = "A' (falsifié)" if leader_malveillant else "A"
            resultat.append((sorted(ilot), f"élit un leader et valide le bloc {bloc}"))
        else:
            resultat.append((sorted(ilot), f"pas de majorité ({len(ilot)} < {q}) : aucune écriture validée"))
    return {"n": n, "q": q, "ilots": resultat}


def chercher_fork(n: int, nb_byzantins: int) -> None:
    """Essaie TOUTES les façons, pour un leader byzantin et ses complices, de
    répartir deux blocs A et B entre les nœuds honnêtes. Affiche si l'une d'elles
    produit un fork. C'est la vérification par la force brute de la borne 3f + 1."""
    from itertools import product
    byz = set(range(1, nb_byzantins + 1))          # le leader (nœud 1) et ses complices
    honnetes = [x for x in range(1, n + 1) if x not in byz]
    f, q = quorum_bft(n)
    essais, forks = 0, []
    for choix in product("AB", repeat=len(honnetes)):
        essais += 1
        r = simuler_bft(n, byzantins=byz, leader=1, equivocation=dict(zip(honnetes, choix)))
        if r["fork"]:
            forks.append("".join(choix))
    print(f"n = {n}, {nb_byzantins} byzantin(s), f toléré = {f}, quorum = {q} : "
          f"{essais} façons de mentir essayées, {len(forks)} provoquent un fork.")
    if forks:
        print(f"  Exemple : les honnêtes {honnetes} reçoivent respectivement {list(forks[0])}.")


# ---------------------------------------------------------------------------
# Scénarios de la séance
# ---------------------------------------------------------------------------

SCENARIOS = {
    1: {"titre": "Raft, 5 nœuds, partition 3 + 2",
        "question": "Un fork apparaît-il ?"},
    2: {"titre": "BFT, 4 nœuds, dont 1 byzantin (le leader, qui ment)",
        "question": "La sûreté tient-elle ?"},
    3: {"titre": "BFT, 4 nœuds, dont 2 byzantins (le leader et un complice)",
        "question": "Et maintenant ?"},
    4: {"titre": "BFT, 7 nœuds, partition 4 + 3",
        "question": "Qui continue ?"},
    5: {"titre": "Bonus — BFT, 7 nœuds, dont 2 byzantins (le leader et un complice)",
        "question": "7 nœuds tolèrent-ils 2 menteurs ?"},
    6: {"titre": "Bonus — Raft, 5 nœuds, leader malveillant",
        "question": "Raft protège-t-il contre un leader qui ment ?"},
}


def afficher_bft(r) -> None:
    print(f"n = {r['n']} nœuds, f toléré = {r['f']}, quorum = {r['q']} votes ; "
          f"byzantins : {sorted(r['byz']) or 'aucun'}")
    if len(r["partitions"]) > 1:
        print("Îlots du réseau : " + " | ".join(str(sorted(i)) for i in r["partitions"]))
    for b, v in r["votes"].items():
        h = sorted(v - r["byz"])
        extra = f" + byzantins {sorted(r['byz'])}" if r["byz"] else ""
        print(f"  Bloc {b} : votes des honnêtes {h}{extra} = {len(v)} vote(s) au maximum")
    for x in r["honnetes"]:
        d = r["decisions"].get(x)
        print(f"  Nœud honnête {x} : " + (f"VALIDE le bloc {d}" if d else "ne valide rien (quorum non atteint)"))
    if r["fork"]:
        print(">>> SÛRETÉ VIOLÉE : deux nœuds honnêtes ont validé des blocs différents (fork).")
    elif r["blocage"]:
        print(">>> BLOCAGE : aucun nœud honnête ne valide. La sûreté est préservée, la vivacité est perdue.")
    else:
        print(">>> SÛRETÉ PRÉSERVÉE : tous les nœuds qui valident ont validé le même bloc.")


def afficher_raft(r, malveillant=False) -> None:
    print(f"n = {r['n']} nœuds, majorité = {r['q']}")
    for ilot, texte in r["ilots"]:
        print(f"  Îlot {ilot} : {texte}")
    if malveillant:
        print(">>> Les suiveurs recopient ce que le leader envoie : Raft suppose que tous les nœuds "
              "sont honnêtes. Un leader malveillant fait valider n'importe quoi.")
    else:
        print(">>> Un seul îlot peut avoir la majorité : pas de fork. "
              "L'îlot minoritaire rattrape son retard quand le réseau se répare.")


def jouer(numero: int, pause: bool = True) -> None:
    s = SCENARIOS[numero]
    print("=" * 78)
    print(f"Scénario {numero} — {s['titre']}")
    print(f"QUESTION : {s['question']}")
    if pause:
        input("Votez, puis appuyez sur Entrée pour lancer la simulation… ")
    print("-" * 78)
    if numero == 1:
        afficher_raft(simuler_raft(5, partitions=[{1, 2, 3}, {4, 5}]))
    elif numero == 2:
        afficher_bft(simuler_bft(4, byzantins={1}, leader=1, equivocation={2: "A", 3: "B", 4: "B"}))
    elif numero == 3:
        afficher_bft(simuler_bft(4, byzantins={1, 2}, leader=1, equivocation={3: "A", 4: "B"}))
    elif numero == 4:
        afficher_bft(simuler_bft(7, partitions=[{1, 2, 3, 4}, {5, 6, 7}]))
    elif numero == 5:
        afficher_bft(simuler_bft(7, byzantins={1, 2}, leader=1,
                                 equivocation={3: "A", 4: "A", 5: "B", 6: "B", 7: "B"}))
    elif numero == 6:
        afficher_raft(simuler_raft(5, leader_malveillant=True), malveillant=True)
    print()


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    pause = "--sans-pause" not in sys.argv
    numeros = [int(a) for a in args] or sorted(SCENARIOS)
    for k in numeros:
        jouer(k, pause=pause)
