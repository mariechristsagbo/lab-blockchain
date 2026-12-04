#!/usr/bin/env bash
# Lab S2, partie 2 — applique VOTRE surcharge de durcissement au réseau en marche.
#   ./appliquer.sh                 applique durci.yaml (dans ce dossier)
#   ./appliquer.sh autre.yaml      applique un autre fichier
#   ./appliquer.sh --voir          affiche la configuration fusionnée, sans rien changer (vérification de syntaxe)
# Docker Compose recrée les conteneurs dont la configuration change. Les registres des pairs et des ordonnanceurs
# sont dans des volumes : ils sont conservés. L'état CouchDB, lui, est reconstruit par chaque pair à partir de ses
# blocs au redémarrage (comptez une minute). Les identifiants CouchDB se lisent dans le fichier .env de ce dossier.
set -euo pipefail
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FABRIC_SAMPLES="${FABRIC_SAMPLES:-$(cd "$ICI/../../fabric-samples" 2>/dev/null && pwd)}"
TN="$FABRIC_SAMPLES/test-network"
[ -d "$TN" ] || { echo "ERREUR : $TN introuvable (définissez FABRIC_SAMPLES)"; exit 1; }
VOIR=0; F="durci.yaml"
for a in "$@"; do case "$a" in --voir) VOIR=1 ;; *) F="$a" ;; esac; done
[ -f "$ICI/$F" ] && F="$ICI/$F"
[ -f "$F" ] || { echo "ERREUR : $F introuvable (copiez modele-durci.yaml en durci.yaml, puis complétez-le)"; exit 1; }
F="$(cd "$(dirname "$F")" && pwd)/$(basename "$F")"

cv=$(docker compose version --short 2>/dev/null | sed 's/^v//')
[ "$(printf '%s\n%s\n' "2.24.4" "$cv" | sort -V | head -1)" = "2.24.4" ] || { echo "ERREUR : Docker Compose $cv ; 2.24.4 ou plus requis (!override, !reset)"; exit 1; }

ENVF=(); [ -f "$ICI/.env" ] && ENVF=(--env-file "$ICI/.env")
cd "$TN"
FICHIERS=(-f compose/compose-bft-test-net.yaml -f compose/docker/docker-compose-bft-test-net.yaml
          -f compose/compose-couch.yaml -f compose/compose-ca.yaml -f "$F")
export DOCKER_SOCK="${DOCKER_HOST:-/var/run/docker.sock}"; DOCKER_SOCK="${DOCKER_SOCK##unix://}"

if [ "$VOIR" = 1 ]; then
  docker compose "${ENVF[@]}" "${FICHIERS[@]}" config; exit 0
fi
# En Raft, orderer4 est arrêté et ne fait pas partie du canal : on le laisse arrêté.
o4=$(docker inspect -f '{{.State.Running}}' orderer4.example.com 2>/dev/null || echo false)
docker compose "${ENVF[@]}" "${FICHIERS[@]}" up -d
[ "$o4" = "true" ] || docker stop orderer4.example.com >/dev/null 2>&1 || true
echo
echo "Surcharge appliquée. Ports publiés désormais :"
docker ps --format 'table {{.Names}}\t{{.Ports}}' | grep -E "NAMES|orderer|peer|couch"
echo "Attendez une minute (reconstruction de l'état), puis vérifiez : ../acte.sh enregistrer"
