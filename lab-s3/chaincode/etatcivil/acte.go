package etatcivil

// Acte est un acte de naissance tel que le stocke la version 2.0 du chaincode.
type Acte struct {
	DocType         string `json:"docType"`
	ID              string `json:"id"`
	Commune         string `json:"commune"`
	DateNaissance   string `json:"dateNaissance"`
	NomEnfant       string `json:"nomEnfant"`
	NomMere         string `json:"nomMere"`
	Sexe            string `json:"sexe"`
	NumeroDossier   string `json:"numeroDossier"` // dossier de la maternité
	Numero          int    `json:"numero"`
	Statut          string `json:"statut"`
	EnregistreLe    string `json:"enregistreLe"`
	EnregistrePar   string `json:"enregistrePar"`
	MotifAnnulation string `json:"motifAnnulation,omitempty" metadata:",optional"`
}

// Statistique compte les actes d'une commune.
type Statistique struct {
	Commune string `json:"commune"`
	Actes   int    `json:"actes"`
}
