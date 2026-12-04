#!/usr/bin/env bash
# Lab S2 — soumettre et lire des actes, en une commande.
#   ./acte.sh enregistrer [ID]      l'Org1 enregistre une naissance (endossée par les deux organisations)
#   ./acte.sh lire ID               lecture sur le pair de l'Org1
#   ./acte.sh annuler ID MOTIF      l'Org2 annule un acte
#   ./acte.sh rafale N              N enregistrements à la suite (pour observer le débit)
# Le client s'adresse au premier ordonnanceur joignable (orderer, orderer2, orderer3, orderer4), comme un client
# réel configuré avec plusieurs ordonnanceurs ; ORDO=orderer2 impose un ordonnanceur précis.
set -uo pipefail
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CANAL="${CANAL:-etatcivil}"
DELAI="${DELAI:-20s}"

declare -A PORT_ORDO=([orderer]=7050 [orderer2]=7052 [orderer3]=7056 [orderer4]=7058)
choisir_ordonnanceur() {
  local o
  for o in ${ORDO:-orderer orderer2 orderer3 orderer4}; do
    if timeout 1 bash -c "exec 3<>/dev/tcp/127.0.0.1/${PORT_ORDO[$o]}" 2>/dev/null; then echo "$o"; return; fi
  done
  echo "${ORDO:-orderer}"
}

invoquer() { # fonction args...
  local f="$1"; shift
  local o; o=$(choisir_ordonnanceur)
  echo "  (ordonnanceur contacté : $o.example.com, port ${PORT_ORDO[$o]})"
  local args; args=$(printf '"%s",' "$@"); args="[${args%,}]"
  local debut; debut=$(date +%s%N)
  peer chaincode invoke -o "localhost:${PORT_ORDO[$o]}" --ordererTLSHostnameOverride "$o.example.com" \
    --tls --cafile "$ORDERER_CA" -C "$CANAL" -n etatcivil \
    --peerAddresses localhost:7051 --tlsRootCertFiles "$PEER0_ORG1_CA" \
    --peerAddresses localhost:9051 --tlsRootCertFiles "$PEER0_ORG2_CA" \
    -c "{\"function\":\"$f\",\"Args\":$args}" --waitForEvent --waitForEventTimeout "$DELAI" 2>&1 \
    | grep -E "committed with status|Error|status:" | grep -v "grpc" | sed 's/ - proposal response.*//' | tail -2
  echo "  ($(( ($(date +%s%N) - debut) / 1000000 )) ms)"
}

case "${1:-}" in
  enregistrer)
    source "$ICI/env-org1.sh" >/dev/null
    id="${2:-ACTE-2026-$(date +%H%M%S)}"
    emp=$(printf 'dossier %s %s' "$id" "$RANDOM" | sha256sum | cut -d' ' -f1)
    echo "→ EnregistrerNaissance $id"
    invoquer EnregistrerNaissance "$id" Cotonou 2026-11-20 "$emp" ;;
  lire)
    source "$ICI/env-org1.sh" >/dev/null
    peer chaincode query -C "$CANAL" -n etatcivil -c "{\"Args\":[\"LireActe\",\"$2\"]}" 2>/dev/null | jq . || echo "  (lecture impossible : voir le message ci-dessus)" ;;
  annuler)
    source "$ICI/env-org2.sh" >/dev/null
    echo "→ AnnulerActe $2"
    invoquer AnnulerActe "$2" "${3:-acte frauduleux}" ;;
  rafale)
    for i in $(seq 1 "${2:-10}"); do "$0" enregistrer "ACTE-2026-$(date +%H%M)$(printf '%02d' "$i")"; done ;;
  *) sed -n '2,6p' "$0" | sed 's/^# \{0,1\}//' ;;
esac
