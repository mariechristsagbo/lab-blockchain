package main

import (
	"log"

	"etatcivil/etatcivil"

	"github.com/hyperledger/fabric-contract-api-go/v2/contractapi"
)

func main() {
	cc, err := contractapi.NewChaincode(&etatcivil.SmartContract{})
	if err != nil {
		log.Panicf("création du chaincode EtatCivil : %v", err)
	}
	if err := cc.Start(); err != nil {
		log.Panicf("démarrage du chaincode EtatCivil : %v", err)
	}
}
