"""Lab S3, partie 2 — vérifier un journal transparent, hors ligne (SQUELETTE À COMPLÉTER).

Algorithmes de la RFC 9162 (§2.1.3.2 et §2.1.4.2), avec la seule bibliothèque hashlib.
Toutes les empreintes sont manipulées en hexadécimal à l'extérieur, en octets à l'intérieur.
"""
import hashlib


def _noeud(g: bytes, d: bytes) -> bytes:
    return hashlib.sha256(b"\x01" + g + d).digest()


def empreinte_feuille(entree: bytes) -> str:
    # À COMPLÉTER
    raise NotImplementedError("empreinte_feuille : à compléter")


def verifier_inclusion(index: int, taille: int, empreinte_feuille_hex: str, chemin: list, racine_hex: str) -> bool:
    """Vrai si la feuille d'indice `index` appartient à l'arbre de taille `taille` et de racine donnée."""
    # À COMPLÉTER
    raise NotImplementedError("verifier_inclusion : à compléter")


def verifier_coherence(taille1: int, taille2: int, racine1_hex: str, racine2_hex: str, preuve: list) -> bool:
    """Vrai si l'arbre de taille2 et de racine2 prolonge l'arbre de taille1 et de racine1 (ajout seul)."""
    # À COMPLÉTER
    raise NotImplementedError("verifier_coherence : à compléter")


def temoin(tetes: dict, nouvelle: tuple, preuves: dict) -> dict:
    """Défi. `tetes` : {client: (taille, racine)} reçues ; `nouvelle` : (taille, racine) publiée plus tard ;
    `preuves` : {client: preuve de cohérence de sa tête vers la nouvelle}. Renvoie un diagnostic."""
    # À COMPLÉTER
    raise NotImplementedError("temoin : à compléter")
