#!/usr/bin/env bash
# Lab S2 — démarrer, arrêter et observer le réseau du lab (Raft à 3 ordonnanceurs, ou SmartBFT à 4).
# S'appuie sur le réseau de test officiel de fabric-samples, placé à côté du dossier lab-s2.
#
#   ./reseau.sh raft        réseau Raft : 3 ordonnanceurs, 2 pairs, CouchDB, AC ; canal « etatcivil »
#   ./reseau.sh bft         réseau SmartBFT : 4 ordonnanceurs, 2 pairs, CouchDB, AC ; canal « etatcivil »
#   ./reseau.sh chaincode [POLITIQUE]   déployer le chaincode etatcivil (politique AND par défaut ; VERSION=1.2 pour une mise à jour)
#   ./reseau.sh etat        ordonnanceurs du canal, hauteur de la chaîne, conteneurs
#   ./reseau.sh leader      qui est le leader Raft ? (d'après les journaux)
#   ./reseau.sh bas         tout arrêter et nettoyer
set -uo pipefail
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FABRIC_SAMPLES="${FABRIC_SAMPLES:-$(cd "$ICI/../fabric-samples" 2>/dev/null && pwd)}"
TN="$FABRIC_SAMPLES/test-network"
CANAL="${CANAL:-etatcivil}"
[ -d "$TN" ] || { echo "ERREUR : $TN introuvable (définissez FABRIC_SAMPLES)"; exit 1; }
export PATH="$FABRIC_SAMPLES/bin:$PATH"
cd "$TN"

ORDERER_CA="$TN/organizations/ordererOrganizations/example.com/tlsca/tlsca.example.com-cert.pem"
# nom:port d'administration
ORDONNANCEURS_RAFT="orderer:7053 orderer2:7055 orderer3:7057"

titre() { printf '\n\033[1;34m== %s ==\033[0m\n' "$*"; }

joindre_ordonnanceur() { # nom port_admin
  local o="$1" p="$2" d="$TN/organizations/ordererOrganizations/example.com/orderers/$1.example.com/tls"
  osnadmin channel join --channelID "$CANAL" --config-block "./channel-artifacts/$CANAL.block" -o "localhost:$p" \
    --ca-file "$ORDERER_CA" --client-cert "$d/server.crt" --client-key "$d/server.key"
}

joindre_pairs() {
  ( set +u; export FABRIC_CFG_PATH="$FABRIC_SAMPLES/config/" VERBOSE=false
    . scripts/envVar.sh
    for org in 1 2; do
      setGlobals $org
      for essai in 1 2 3 4 5; do peer channel join -b "./channel-artifacts/$CANAL.block" && break; sleep 3; done
    done
    for org in 1 2; do . scripts/setAnchorPeer.sh $org "$CANAL"; done ) 2>&1 | grep -E "Successfully submitted|Anchor peer set|Error" | grep -v "grpc"
}

creer_canal_raft3() {
  titre "Canal $CANAL : bloc de genèse (profil ChannelUsingRaft3)"
  mkdir -p raft3-config channel-artifacts
  cp "$ICI/raft3-config/configtx.yaml" raft3-config/configtx.yaml
  FABRIC_CFG_PATH="$TN/raft3-config" configtxgen -profile ChannelUsingRaft3 \
    -outputBlock "./channel-artifacts/$CANAL.block" -channelID "$CANAL" 2>&1 | tail -1
  titre "Les 3 ordonnanceurs rejoignent le canal (osnadmin)"
  sleep 2
  for op in $ORDONNANCEURS_RAFT; do joindre_ordonnanceur "${op%%:*}" "${op##*:}"; done
  titre "Les pairs rejoignent le canal"
  sleep 3
  joindre_pairs
}

case "${1:-}" in
  raft)
    titre "Démarrage : matériel cryptographique par les AC, 4 ordonnanceurs, 2 pairs, CouchDB"
    ./network.sh down >/dev/null 2>&1
    ./network.sh up -bft -ca -s couchdb || exit 1
    titre "orderer4 n'appartient pas au réseau Raft : on l'arrête"
    docker stop orderer4.example.com
    creer_canal_raft3
    "$0" etat ;;
  bft)
    titre "Démarrage SmartBFT : 4 ordonnanceurs, canal $CANAL"
    ./network.sh down >/dev/null 2>&1
    ./network.sh up createChannel -c "$CANAL" -bft -ca -s couchdb || exit 1
    "$0" etat ;;
  canal)       # recréer seulement le canal Raft à 3 (réseau déjà démarré)
    creer_canal_raft3 ;;
  chaincode)
    POL="${2:-AND('Org1MSP.peer','Org2MSP.peer')}"
    titre "Déploiement du chaincode etatcivil, politique $POL"
    ( cd "$ICI/chaincode" && go mod tidy ) || exit 1
    ./network.sh deployCC -c "$CANAL" -ccn etatcivil -ccp "$ICI/chaincode" -ccl go -ccv "${VERSION:-1.0}" -ccep "$POL" ;;
  etat)
    titre "Ordonnanceurs et canal"
    for op in orderer:7053 orderer2:7055 orderer3:7057 orderer4:7059; do
      o="${op%%:*}"; p="${op##*:}"; d="$TN/organizations/ordererOrganizations/example.com/orderers/$o.example.com/tls"
      r=$(timeout 5 osnadmin channel list --channelID "$CANAL" -o "localhost:$p" --ca-file "$ORDERER_CA" \
          --client-cert "$d/server.crt" --client-key "$d/server.key" 2>/dev/null | sed -n '/{/,$p' | jq -c '{status, consensusRelation, height}' 2>/dev/null)
      printf '  %-10s %s\n' "$o" "${r:-injoignable ou hors du canal}"
    done
    titre "Conteneurs"
    docker ps -a --format "table {{.Names}}\t{{.Status}}" | grep -E "NAMES|orderer|peer|couch|ca_" ;;
  leader)
    for o in orderer orderer2 orderer3; do
      docker logs "$o.example.com" 2>&1 | grep -E "Raft leader changed|became leader" | tail -1 | sed "s/^/  $o : /"
    done ;;
  bas)
    ./network.sh down; rm -rf raft3-config ;;
  *)
    sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//' ;;
esac
