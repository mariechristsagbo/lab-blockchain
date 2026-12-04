"""Lab S3, partie 2 — construction d'un journal transparent (FOURNI : sert à produire les vecteurs).

Conventions de la RFC 9162 : feuille = SHA-256(0x00 ‖ entrée), nœud = SHA-256(0x01 ‖ gauche ‖ droite).
"""
import hashlib


def feuille(entree: bytes) -> bytes:
    return hashlib.sha256(b"\x00" + entree).digest()


def noeud(g: bytes, d: bytes) -> bytes:
    return hashlib.sha256(b"\x01" + g + d).digest()


def _k(n: int) -> int:
    k = 1
    while k * 2 < n:
        k *= 2
    return k


def mth(entrees: list) -> bytes:
    n = len(entrees)
    if n == 0:
        return hashlib.sha256(b"").digest()
    if n == 1:
        return feuille(entrees[0])
    k = _k(n)
    return noeud(mth(entrees[:k]), mth(entrees[k:]))


def chemin(m: int, entrees: list) -> list:
    """Chemin d'audit de l'entrée m (RFC 9162, §2.1.3.1)."""
    n = len(entrees)
    if n <= 1:
        return []
    k = _k(n)
    if m < k:
        return chemin(m, entrees[:k]) + [mth(entrees[k:])]
    return chemin(m - k, entrees[k:]) + [mth(entrees[:k])]


def _subproof(m: int, entrees: list, complet: bool) -> list:
    n = len(entrees)
    if m == n:
        return [] if complet else [mth(entrees)]
    k = _k(n)
    if m <= k:
        return _subproof(m, entrees[:k], complet) + [mth(entrees[k:])]
    return _subproof(m - k, entrees[k:], False) + [mth(entrees[:k])]


def preuve_coherence(m: int, entrees: list) -> list:
    """Preuve de cohérence de la taille m vers la taille len(entrees) (RFC 9162, §2.1.4.1)."""
    if m == 0 or m == len(entrees):
        return []
    return _subproof(m, entrees, True)
