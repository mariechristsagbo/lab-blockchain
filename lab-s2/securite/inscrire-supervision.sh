#!/usr/bin/env bash
# Lab S2, approfondissement (FOURNI) — une identité « supervision » par AC, pour que Prometheus
# présente un certificat client aux services d'opérations passés en TLS mutuel.
# Produit securite/{org1,org2,orderer}/{client.crt,client.key,ca.pem}.
set -euo pipefail
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FABRIC_SAMPLES="${FABRIC_SAMPLES:-$(cd "$ICI/../fabric-samples" && pwd)}"
TN="$FABRIC_SAMPLES/test-network"
export PATH="$FABRIC_SAMPLES/bin:$PATH"
MDP="${MDP_SUPERVISION:-$(openssl rand -hex 12)}"
for entree in org1:ca-org1:7054:peerOrganizations/org1.example.com:org1 \
              org2:ca-org2:8054:peerOrganizations/org2.example.com:org2 \
              orderer:ca-orderer:9054:ordererOrganizations/example.com:ordererOrg; do
  IFS=: read nom ca port dossier dca <<< "$entree"
  CA_PEM="$TN/organizations/fabric-ca/$dca/ca-cert.pem"
  export FABRIC_CA_CLIENT_HOME="$TN/organizations/$dossier"       # le registraire de cette AC
  fabric-ca-client register --caname "$ca" --id.name supervision --id.secret "$MDP" --id.type client \
    --tls.certfiles "$CA_PEM" >/dev/null 2>&1 || echo "  ($nom : identité déjà inscrite)"
  M=$(mktemp -d)
  fabric-ca-client enroll -u "https://supervision:$MDP@localhost:$port" --caname "$ca" -M "$M" \
    --tls.certfiles "$CA_PEM" >/dev/null 2>&1 || { echo "ERREUR : inscription supervision ($nom)"; exit 1; }
  mkdir -p "$ICI/securite/$nom"
  cp "$M/signcerts/"* "$ICI/securite/$nom/client.crt"
  cp "$M/keystore/"* "$ICI/securite/$nom/client.key"
  cp "$CA_PEM" "$ICI/securite/$nom/ca.pem"
  chmod 600 "$ICI/securite/$nom/client.key"; rm -rf "$M"
  echo "  $nom : $(openssl x509 -in "$ICI/securite/$nom/client.crt" -noout -subject -enddate | tr '\n' ' ')"
done
