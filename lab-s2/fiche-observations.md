# Lab S2, partie 1 — Fiche d'observations

**Binôme :** ______________________ · **Date :** __________

| # | Expérience | Commande(s) | Heure | Ce que vous observez (sorties, journaux) |
|---|---|---|---|---|
| 1 | Réseau Raft, 3 ordonnanceurs : une transaction | | | |
| 2 | Arrêt du leader Raft | | | |
| 3 | Transaction juste après l'arrêt du leader | | | |
| 4 | Élection du nouveau leader (ligne de journal) | | | |
| 5 | Arrêt d'un deuxième ordonnanceur Raft | | | |
| 6 | Lecture pendant l'arrêt | | | |
| 7 | Relance ; l'acte soumis pendant l'arrêt existe-t-il ? | | | |
| 8 | SmartBFT, 4 ordonnanceurs : arrêt d'un ordonnanceur | | | |
| 9 | SmartBFT : arrêt d'un deuxième | | | |
| 10 | SmartBFT : isolement d'un ordonnanceur, puis reconnexion | | | |

## Questions
1. Combien d'ordonnanceurs Raft et SmartBFT faut-il pour tolérer 2 défaillances ? Pourquoi les nombres diffèrent-ils ?
2. Quand le réseau s'arrête, perd-on des données déjà inscrites ? Que se passe-t-il pour les transactions soumises pendant l'arrêt ?
3. Combien de temps le réseau Raft met-il à élire un nouveau leader ? Où le voyez-vous ?
4. Qu'avez-vous observé pendant l'isolement d'un ordonnanceur SmartBFT ?
