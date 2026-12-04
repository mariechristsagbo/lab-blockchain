"""Lab S2 — la « passerelle de consultation » de l'équipe précédente (FOURNIE, et volontairement mal configurée).

Un petit service HTTP qui relaie des lectures et des enregistrements d'actes vers le réseau, avec la commande peer.
  GET  /acte/<ID>        lire un acte
  POST /acte             enregistrer un acte (JSON : id, commune, dateNaissance, empreinteDossier)
  GET  /sante            état du service

Lancement (tel que l'a laissé l'équipe précédente) :  python3 passerelle.py
Options : --hote 127.0.0.1  --port 8080  --identite CHEMIN_MSP  --tls CERT.pem CLE.pem  --jeton FICHIER
"""
import argparse
import datetime as dt
import json
import os
import re
import ssl
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ICI = Path(__file__).resolve().parent
SAMPLES = Path(os.environ.get("FABRIC_SAMPLES", ICI.parent.parent / "fabric-samples")).resolve()
TN = SAMPLES / "test-network"
O1 = TN / "organizations/peerOrganizations/org1.example.com"
O2 = TN / "organizations/peerOrganizations/org2.example.com"
ORDERER_CA = TN / "organizations/ordererOrganizations/example.com/tlsca/tlsca.example.com-cert.pem"
FORMAT_ID = re.compile(r"^ACTE-[0-9]{4}-[0-9]{4,6}$")


def environnement(msp: Path) -> dict:
    env = dict(os.environ)
    env.update(PATH=f"{SAMPLES / 'bin'}{os.pathsep}{env.get('PATH', '')}", FABRIC_CFG_PATH=str(SAMPLES / "config"),
               CORE_PEER_TLS_ENABLED="true", CORE_PEER_LOCALMSPID="Org1MSP", CORE_PEER_ADDRESS="localhost:7051",
               CORE_PEER_TLS_ROOTCERT_FILE=str(O1 / "tlsca/tlsca.org1.example.com-cert.pem"),
               CORE_PEER_MSPCONFIGPATH=str(msp))
    return env


class Passerelle(BaseHTTPRequestHandler):
    msp: Path = O1 / "users/passerelle@org1.example.com/msp"
    jeton: str | None = None

    def _repondre(self, code: int, corps: dict) -> None:
        donnees = json.dumps(corps, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(donnees)))
        self.end_headers()
        self.wfile.write(donnees)

    def _autorise(self) -> bool:
        if self.jeton is None:            # l'équipe précédente n'avait prévu aucune authentification
            return True
        return self.headers.get("Authorization", "") == f"Bearer {self.jeton}"

    def _peer(self, args: list) -> subprocess.CompletedProcess:
        return subprocess.run(["peer", *args], env=environnement(self.msp), capture_output=True, text=True, timeout=40)

    def do_GET(self) -> None:
        if self.path == "/sante":
            return self._repondre(200, {"statut": "ok", "identite": self.msp.parent.name})
        m = re.fullmatch(r"/acte/([A-Z0-9-]+)", self.path)
        if not m:
            return self._repondre(404, {"erreur": "inconnu"})
        if not self._autorise():
            return self._repondre(401, {"erreur": "authentification requise"})
        r = self._peer(["chaincode", "query", "-C", "etatcivil", "-n", "etatcivil",
                        "-c", json.dumps({"Args": ["LireActe", m.group(1)]})])
        if r.returncode != 0:
            return self._repondre(404, {"erreur": r.stderr.strip().splitlines()[-1][-200:]})
        self._repondre(200, json.loads(r.stdout))

    def do_POST(self) -> None:
        if self.path != "/acte":
            return self._repondre(404, {"erreur": "inconnu"})
        if not self._autorise():
            return self._repondre(401, {"erreur": "authentification requise"})
        try:
            a = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            args = [a["id"], a["commune"], a["dateNaissance"], a["empreinteDossier"]]
        except (ValueError, KeyError):
            return self._repondre(400, {"erreur": "JSON attendu : id, commune, dateNaissance, empreinteDossier"})
        if not FORMAT_ID.match(args[0]):
            return self._repondre(400, {"erreur": "identifiant invalide"})
        r = self._peer(["chaincode", "invoke", "-o", "localhost:7050", "--ordererTLSHostnameOverride",
                        "orderer.example.com", "--tls", "--cafile", str(ORDERER_CA), "-C", "etatcivil", "-n",
                        "etatcivil", "--peerAddresses", "localhost:7051", "--tlsRootCertFiles",
                        str(O1 / "tlsca/tlsca.org1.example.com-cert.pem"), "--peerAddresses", "localhost:9051",
                        "--tlsRootCertFiles", str(O2 / "tlsca/tlsca.org2.example.com-cert.pem"),
                        "-c", json.dumps({"function": "EnregistrerNaissance", "Args": args}), "--waitForEvent"])
        if r.returncode != 0:
            return self._repondre(502, {"erreur": r.stderr.strip().splitlines()[-1][-300:]})
        self._repondre(201, {"enregistre": args[0]})

    def log_message(self, fmt, *args) -> None:  # journal d'accès simple
        with open(ICI / "passerelle.log", "a", encoding="utf-8") as f:
            f.write(f"{dt.datetime.now().isoformat(timespec='seconds')} {self.client_address[0]} {fmt % args}\n")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--hote", default="0.0.0.0")
    p.add_argument("--port", type=int, default=8080)
    p.add_argument("--identite", type=Path, help="dossier MSP de l'identité utilisée par la passerelle")
    p.add_argument("--tls", nargs=2, metavar=("CERT", "CLE"))
    p.add_argument("--jeton", type=Path, help="fichier contenant le jeton d'accès attendu")
    a = p.parse_args()
    if a.identite:
        Passerelle.msp = a.identite.resolve()
    if a.jeton:
        Passerelle.jeton = a.jeton.read_text().strip()
    serveur = ThreadingHTTPServer((a.hote, a.port), Passerelle)
    schema = "http"
    if a.tls:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        ctx.load_cert_chain(*a.tls)
        serveur.socket = ctx.wrap_socket(serveur.socket, server_side=True)
        schema = "https"
    print(f"passerelle à l'écoute sur {schema}://{a.hote}:{a.port} avec l'identité {Passerelle.msp.parent.name}")
    serveur.serve_forever()


if __name__ == "__main__":
    main()
