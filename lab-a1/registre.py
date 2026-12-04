"""Lab A1 — un mini-registre d'attestations de diplômes (SQUELETTE À COMPLÉTER).

Conventions : sérialisation canonique, arbre de Merkle de la RFC 9162 (préfixes 0x00 et 0x01),
blocs chaînés par l'empreinte de leur en-tête, signatures Ed25519 sur l'empreinte du bloc.
"""
import hashlib
import json

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

GENESE = "0" * 64


# ----------------------------------------------------------------- A. les briques
def canonique(obj) -> bytes:
    """Sérialisation canonique : clés triées, sans espaces, UTF-8 (FOURNI)."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def h(donnees: bytes) -> str:
    """Empreinte SHA-256 en hexadécimal (FOURNI)."""
    return hashlib.sha256(donnees).hexdigest()


def feuille(attestation: dict) -> bytes:
    """Empreinte de feuille : SHA-256(0x00 ‖ canonique(attestation)), 32 octets."""
    return hashlib.sha256(b"\x00" + canonique(attestation)).digest()


def noeud(gauche: bytes, droite: bytes) -> bytes:
    """Empreinte de nœud : SHA-256(0x01 ‖ gauche ‖ droite), 32 octets."""
    return hashlib.sha256(b"\x01" + gauche + droite).digest()


def _coupure(n: int) -> int:
    """La plus grande puissance de 2 strictement inférieure à n (n ≥ 2)."""
    k = 1
    while k * 2 < n:
        k *= 2
    return k


def _mth(feuilles: list) -> bytes:
    """Racine d'une liste d'empreintes de feuilles, récursive (RFC 9162, §2.1.1) :
    liste vide → SHA-256(b"") ; une feuille → elle-même ; sinon on coupe en k = _coupure(n)
    et on renvoie noeud(_mth(gauche), _mth(droite))."""
    n = len(feuilles)
    if n == 0:                          # arbre vide : empreinte de la chaîne vide
        return hashlib.sha256(b"").digest()
    if n == 1:                          # une seule feuille : c'est la racine
        return feuilles[0]
    k = _coupure(n)                     # plus grande puissance de 2 strictement < n
    return noeud(_mth(feuilles[:k]), _mth(feuilles[k:]))


def racine_merkle(attestations: list) -> str:
    """Racine de Merkle d'une liste d'attestations, en hexadécimal."""
    feuilles = [feuille(a) for a in attestations]   # attestations → empreintes brutes
    return _mth(feuilles).hex()                      # hexadécimal seulement à la fin


def _chemin(m: int, feuilles: list) -> list:
    """Chemin d'audit de la feuille m (RFC 9162, §2.1.3.1), sous forme d'empreintes brutes :
    si m est à gauche de la coupure k, chemin dans la partie gauche + racine de la partie droite ;
    sinon, chemin dans la partie droite (indice m − k) + racine de la partie gauche."""
    # À COMPLÉTER
    raise NotImplementedError("_chemin : à compléter")


def preuve_inclusion(attestations: list, m: int) -> list:
    """Chemin d'audit de l'attestation d'indice m : liste d'empreintes hexadécimales, de la feuille vers la racine."""
    # À COMPLÉTER
    raise NotImplementedError("preuve_inclusion : à compléter")


def verifier_inclusion(attestation: dict, m: int, n: int, chemin: list, racine_hex: str) -> bool:
    """Vérifie qu'une attestation est la feuille m d'un arbre de taille n et de racine donnée (RFC 9162, §2.1.3.2)."""
    # À COMPLÉTER
    raise NotImplementedError("verifier_inclusion : à compléter")


# ------------------------------------------------------------------- B. les blocs
def creer_bloc(index: int, precedent: str, attestations: list, horodatage: str, emetteur: str) -> dict:
    """Un bloc = {"entete": {index, precedent, racine, horodatage, emetteur}, "attestations": [...], "signatures": {}}.
    La racine est celle des attestations du bloc."""
    # À COMPLÉTER
    raise NotImplementedError("creer_bloc : à compléter")


def hash_bloc(bloc: dict) -> str:
    """Empreinte d'un bloc : SHA-256 de son en-tête canonique (les signatures n'en font pas partie)."""
    # À COMPLÉTER
    raise NotImplementedError("hash_bloc : à compléter")


def signer_bloc(bloc: dict, org: str, cle: Ed25519PrivateKey) -> None:
    """Ajoute bloc["signatures"][org] = signature Ed25519 (hexadécimal) des 32 octets de l'empreinte du bloc."""
    # À COMPLÉTER
    raise NotImplementedError("signer_bloc : à compléter")


def signature_valide(bloc: dict, org: str, cle_pub_hex: str) -> bool:
    """Vrai si la signature de `org` sur ce bloc est valide pour la clé publique donnée (hexadécimal).
    Faux si la signature est absente, mal formée ou fausse (attrapez InvalidSignature, KeyError, ValueError)."""
    # À COMPLÉTER
    raise NotImplementedError("signature_valide : à compléter")


# --------------------------------------------------------------- C. le vérificateur
def verifier_chaine(chaine: list, annuaire: dict, seuil: int = 1):
    """Renvoie (True, None) si la chaîne est correcte, sinon (False, index du premier bloc fautif)."""
    # À COMPLÉTER
    raise NotImplementedError("verifier_chaine : à compléter")
