package etatcivil

// Un faux pair, en mémoire, qui imite les règles de Fabric dont l'audit a besoin :
//   - pendant la simulation, GetState lit l'état ENGAGÉ (il ne voit pas les PutState de la même transaction) ;
//   - les écritures sont mises de côté, puis engagées par valider() ;
//   - l'horodatage est celui de la transaction, identique pour tous les endosseurs.
// Il n'imite PAS l'endossement, l'ordonnancement ni le contrôle MVCC.

import (
	"crypto/x509"
	"encoding/json"
	"fmt"
	"sort"
	"strings"
	"time"

	"github.com/hyperledger/fabric-chaincode-go/v2/pkg/cid"
	"github.com/hyperledger/fabric-chaincode-go/v2/shim"
	"github.com/hyperledger/fabric-contract-api-go/v2/contractapi"
	"github.com/hyperledger/fabric-protos-go-apiv2/ledger/queryresult"
	"google.golang.org/protobuf/types/known/timestamppb"
)

var horodatageTx = time.Date(2026, 11, 21, 9, 30, 0, 0, time.UTC)

type fauxStub struct {
	shim.ChaincodeStubInterface // méthodes non imitées : panique si on les appelle
	etat                        map[string][]byte
	ecritures                   map[string][]byte
	prive                       map[string][]byte
	transitoire                 map[string][]byte
	requetesRiches              int
}

func nouveauStub() *fauxStub {
	return &fauxStub{etat: map[string][]byte{}, ecritures: map[string][]byte{}, prive: map[string][]byte{},
		transitoire: map[string][]byte{}}
}

func (s *fauxStub) GetState(cle string) ([]byte, error) { return s.etat[cle], nil }
func (s *fauxStub) PutState(cle string, v []byte) error {
	s.ecritures[cle] = append([]byte(nil), v...)
	return nil
}
func (s *fauxStub) DelState(cle string) error { s.ecritures[cle] = nil; return nil }
func (s *fauxStub) GetTxTimestamp() (*timestamppb.Timestamp, error) {
	return timestamppb.New(horodatageTx), nil
}
func (s *fauxStub) GetTxID() string                          { return "tx-audit" }
func (s *fauxStub) SetEvent(string, []byte) error            { return nil }
func (s *fauxStub) GetTransient() (map[string][]byte, error) { return s.transitoire, nil }
func (s *fauxStub) PutPrivateData(col, cle string, v []byte) error {
	s.prive[col+"/"+cle] = v
	return nil
}
func (s *fauxStub) GetPrivateData(col, cle string) ([]byte, error) { return s.prive[col+"/"+cle], nil }
func (s *fauxStub) CreateCompositeKey(t string, a []string) (string, error) {
	return shim.CreateCompositeKey(t, a)
}

// GetQueryResult : une requête riche minimale (égalité sur les champs du sélecteur), sur l'état engagé.
func (s *fauxStub) GetQueryResult(requete string) (shim.StateQueryIteratorInterface, error) {
	s.requetesRiches++
	var q struct {
		Selector map[string]string `json:"selector"`
	}
	if err := json.Unmarshal([]byte(requete), &q); err != nil {
		return nil, err
	}
	cles := make([]string, 0, len(s.etat))
	for k := range s.etat {
		cles = append(cles, k)
	}
	sort.Strings(cles)
	var trouves []*queryresult.KV
	for _, k := range cles {
		var doc map[string]any
		if json.Unmarshal(s.etat[k], &doc) != nil {
			continue
		}
		ok := true
		for champ, val := range q.Selector {
			if fmt.Sprint(doc[champ]) != val {
				ok = false
			}
		}
		if ok {
			trouves = append(trouves, &queryresult.KV{Key: k, Value: s.etat[k]})
		}
	}
	return &fauxIterateur{kv: trouves}, nil
}

// valider engage les écritures de la transaction, comme le ferait la validation d'un bloc.
func (s *fauxStub) valider() {
	for k, v := range s.ecritures {
		if v == nil {
			delete(s.etat, k)
		} else {
			s.etat[k] = v
		}
	}
	s.ecritures = map[string][]byte{}
}

// copie : un deuxième pair, qui part du même état engagé.
func (s *fauxStub) copie() *fauxStub {
	c := nouveauStub()
	for k, v := range s.etat {
		c.etat[k] = append([]byte(nil), v...)
	}
	return c
}

func (s *fauxStub) etatContient(texte string) bool {
	for _, v := range s.etat {
		if strings.Contains(string(v), texte) {
			return true
		}
	}
	return false
}

type fauxIterateur struct {
	kv []*queryresult.KV
	i  int
}

func (it *fauxIterateur) HasNext() bool { return it.i < len(it.kv) }
func (it *fauxIterateur) Next() (*queryresult.KV, error) {
	it.i++
	return it.kv[it.i-1], nil
}
func (it *fauxIterateur) Close() error { return nil }

// ---------------------------------------------------------------- identité et contexte
type fausseIdentite struct {
	msp       string
	attributs map[string]string
}

func (f *fausseIdentite) GetID() (string, error)    { return "x509::CN=" + f.msp, nil }
func (f *fausseIdentite) GetMSPID() (string, error) { return f.msp, nil }
func (f *fausseIdentite) GetAttributeValue(a string) (string, bool, error) {
	v, ok := f.attributs[a]
	return v, ok, nil
}
func (f *fausseIdentite) AssertAttributeValue(a, v string) error {
	if f.attributs[a] != v {
		return fmt.Errorf("l'attribut %s ne vaut pas %s", a, v)
	}
	return nil
}
func (f *fausseIdentite) GetX509Certificate() (*x509.Certificate, error) { return nil, nil }

type fauxContexte struct {
	contractapi.TransactionContext
	stub     *fauxStub
	identite *fausseIdentite
}

func (c *fauxContexte) GetStub() shim.ChaincodeStubInterface  { return c.stub }
func (c *fauxContexte) GetClientIdentity() cid.ClientIdentity { return c.identite }

func contexte(stub *fauxStub, msp string, attributs map[string]string) *fauxContexte {
	return &fauxContexte{stub: stub, identite: &fausseIdentite{msp: msp, attributs: attributs}}
}
