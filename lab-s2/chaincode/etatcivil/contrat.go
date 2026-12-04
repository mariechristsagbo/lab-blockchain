// Package etatcivil — chaincode « etatcivil » version 1.0, EN EXPLOITATION dans le réseau du Lab S2.
// Registre d'actes de naissance réduit à l'essentiel : aucune donnée personnelle, seulement l'empreinte
// salée du dossier, qui reste au service d'état civil.
package etatcivil

import (
	"encoding/json"
	"fmt"
	"regexp"
	"time"

	"github.com/hyperledger/fabric-contract-api-go/v2/contractapi"
)

const (
	ServiceEtatCivil  = "Org1MSP"
	OrganismeRegional = "Org2MSP"
)

var (
	formatID        = regexp.MustCompile(`^ACTE-[0-9]{4}-[0-9]{4,6}$`)
	formatEmpreinte = regexp.MustCompile(`^[0-9a-f]{64}$`)
)

type Acte struct {
	DocType          string `json:"docType"`
	ID               string `json:"id"`
	Commune          string `json:"commune"`
	DateNaissance    string `json:"dateNaissance"`
	EmpreinteDossier string `json:"empreinteDossier"`
	Statut           string `json:"statut"`
	EnregistreLe     string `json:"enregistreLe"`
	EnregistrePar    string `json:"enregistrePar"`
	MotifAnnulation  string `json:"motifAnnulation,omitempty" metadata:",optional"`
}

type SmartContract struct {
	contractapi.Contract
}

func exigerOrganisation(ctx contractapi.TransactionContextInterface, msp string) error {
	appelant, err := ctx.GetClientIdentity().GetMSPID()
	if err != nil {
		return err
	}
	if appelant != msp {
		return fmt.Errorf("accès refusé : %s n'est pas %s", appelant, msp)
	}
	return nil
}

// EnregistrerNaissance — réservé au service d'état civil.
func (s *SmartContract) EnregistrerNaissance(ctx contractapi.TransactionContextInterface,
	id, commune, dateNaissance, empreinteDossier string) error {
	if err := exigerOrganisation(ctx, ServiceEtatCivil); err != nil {
		return err
	}
	if !formatID.MatchString(id) {
		return fmt.Errorf("identifiant invalide : %s", id)
	}
	if !formatEmpreinte.MatchString(empreinteDossier) {
		return fmt.Errorf("empreinte invalide : 64 caractères hexadécimaux attendus")
	}
	if _, err := time.Parse("2006-01-02", dateNaissance); err != nil {
		return fmt.Errorf("date invalide : %s", dateNaissance)
	}
	existant, err := ctx.GetStub().GetState(id)
	if err != nil {
		return err
	}
	if existant != nil {
		return fmt.Errorf("l'acte %s existe déjà", id)
	}
	ts, err := ctx.GetStub().GetTxTimestamp()
	if err != nil {
		return err
	}
	acte := Acte{DocType: "acte", ID: id, Commune: commune, DateNaissance: dateNaissance,
		EmpreinteDossier: empreinteDossier, Statut: "valide",
		EnregistreLe: ts.AsTime().UTC().Format(time.RFC3339), EnregistrePar: ServiceEtatCivil}
	octets, err := json.Marshal(acte)
	if err != nil {
		return err
	}
	return ctx.GetStub().PutState(id, octets)
}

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

// AnnulerActe — réservé à l'organisme régional.
func (s *SmartContract) AnnulerActe(ctx contractapi.TransactionContextInterface, id, motif string) error {
	if err := exigerOrganisation(ctx, OrganismeRegional); err != nil {
		return err
	}
	acte, err := s.LireActe(ctx, id)
	if err != nil {
		return err
	}
	if acte.Statut == "annule" {
		return fmt.Errorf("l'acte %s est déjà annulé", id)
	}
	acte.Statut, acte.MotifAnnulation = "annule", motif
	octets, err := json.Marshal(acte)
	if err != nil {
		return err
	}
	return ctx.GetStub().PutState(id, octets)
}
