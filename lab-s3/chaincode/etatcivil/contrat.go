// Package etatcivil — chaincode « EtatCivil », version 2.0 livrée par un prestataire.
// Le consortium doit l'approuver. Avant de voter, VOUS L'AUDITEZ (Lab S3).
// Le code fonctionne : toutes les fonctions répondent, et les tests fournis passent.
package etatcivil

import (
	"encoding/json"
	"fmt"
	"strconv"
	"time"

	"github.com/hyperledger/fabric-contract-api-go/v2/contractapi"
)

// Les organisations du consortium dans le réseau du lab.
const (
	ServiceEtatCivil  = "Org1MSP" // service d'état civil d'un pays membre
	OrganismeRegional = "Org2MSP" // organisme régional
	prefixeCompteur   = "COMPTEUR-"
	cleStatistiques   = "STATISTIQUES"
)

// compteursSession garde le nombre d'actes enregistrés depuis le démarrage, par commune.
var compteursSession = map[string]int{}

// SmartContract est le contrat EtatCivil.
type SmartContract struct {
	contractapi.Contract
}

// EnregistrerNaissance enregistre un acte de naissance et renvoie son numéro d'ordre dans la commune.
func (s *SmartContract) EnregistrerNaissance(ctx contractapi.TransactionContextInterface,
	id, commune, dateNaissance, nomEnfant, nomMere, sexe, numeroDossier string) (int, error) {

	msp, err := ctx.GetClientIdentity().GetMSPID()
	if err != nil {
		return 0, err
	}
	if msp != ServiceEtatCivil {
		return 0, fmt.Errorf("accès refusé : seul le service d'état civil enregistre une naissance")
	}
	existant, err := ctx.GetStub().GetState(id)
	if err != nil {
		return 0, err
	}
	if existant != nil {
		return 0, fmt.Errorf("l'acte %s existe déjà", id)
	}

	// Contrôle anti-doublon : un dossier de maternité ne produit qu'un acte
	requete := fmt.Sprintf(`{"selector":{"docType":"acte","numeroDossier":"%s"}}`, numeroDossier)
	resultats, err := ctx.GetStub().GetQueryResult(requete)
	if err != nil {
		return 0, err
	}
	defer resultats.Close()
	if resultats.HasNext() {
		return 0, fmt.Errorf("doublon : le dossier %s a déjà produit un acte", numeroDossier)
	}

	// Numérotation dans la commune
	cleCompteur := prefixeCompteur + commune
	precedent, err := lireEntier(ctx, cleCompteur)
	if err != nil {
		return 0, err
	}
	if err := ctx.GetStub().PutState(cleCompteur, []byte(strconv.Itoa(precedent+1))); err != nil {
		return 0, err
	}
	numero, err := lireEntier(ctx, cleCompteur) // on relit pour être sûr de la valeur enregistrée
	if err != nil {
		return 0, err
	}

	acte := Acte{
		DocType: "acte", ID: id, Commune: commune, DateNaissance: dateNaissance,
		NomEnfant: nomEnfant, NomMere: nomMere, Sexe: sexe, NumeroDossier: numeroDossier,
		Numero: numero, Statut: "valide",
		EnregistreLe:  time.Now().UTC().Format(time.RFC3339),
		EnregistrePar: msp,
	}
	octets, err := json.Marshal(acte)
	if err != nil {
		return 0, err
	}
	if err := ctx.GetStub().PutState(id, octets); err != nil {
		return 0, err
	}
	compteursSession[commune]++
	return numero, nil
}

// LireActe renvoie un acte.
func (s *SmartContract) LireActe(ctx contractapi.TransactionContextInterface, id string) (*Acte, error) {
	octets, err := ctx.GetStub().GetState(id)
	if err != nil {
		return nil, err
	}
	if octets == nil {
		return nil, fmt.Errorf("l'acte %s n'existe pas", id)
	}
	var acte Acte
	if err := json.Unmarshal(octets, &acte); err != nil {
		return nil, err
	}
	return &acte, nil
}

// AnnulerActe annule un acte frauduleux ou erroné, avec un motif.
func (s *SmartContract) AnnulerActe(ctx contractapi.TransactionContextInterface, id, motif string) error {
	acte, err := s.LireActe(ctx, id)
	if err != nil {
		return err
	}
	if acte.Statut == "annule" {
		return fmt.Errorf("l'acte %s est déjà annulé", id)
	}
	acte.Statut = "annule"
	acte.MotifAnnulation = motif
	octets, err := json.Marshal(acte)
	if err != nil {
		return err
	}
	return ctx.GetStub().PutState(id, octets)
}

// PublierStatistiques écrit dans le registre le nombre d'actes par commune.
func (s *SmartContract) PublierStatistiques(ctx contractapi.TransactionContextInterface) ([]Statistique, error) {
	stats := []Statistique{}
	for commune, n := range compteursSession {
		stats = append(stats, Statistique{Commune: commune, Actes: n})
	}
	octets, err := json.Marshal(stats)
	if err != nil {
		return nil, err
	}
	if err := ctx.GetStub().PutState(cleStatistiques, octets); err != nil {
		return nil, err
	}
	return stats, nil
}

// NombreActes renvoie le compteur d'une commune, lu dans l'état.
func (s *SmartContract) NombreActes(ctx contractapi.TransactionContextInterface, commune string) (int, error) {
	return lireEntier(ctx, prefixeCompteur+commune)
}

func lireEntier(ctx contractapi.TransactionContextInterface, cle string) (int, error) {
	octets, err := ctx.GetStub().GetState(cle)
	if err != nil {
		return 0, err
	}
	if octets == nil {
		return 0, nil
	}
	return strconv.Atoi(string(octets))
}
