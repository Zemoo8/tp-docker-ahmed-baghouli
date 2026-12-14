package main

import (
	"fmt"
	"log"
	"net/http"
	"os"
)

func main() {
	version := os.Getenv("APP_VERSION")
	if version == "" {
		version = "inconnue"
	}
	http.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		host, _ := os.Hostname()
		fmt.Fprintf(w, "Bonjour depuis le conteneur Go %s (version %s)\n", host, version)
	})
	log.Println("Serveur Go en écoute sur le port 8080")
	log.Fatal(http.ListenAndServe("0.0.0.0:8080", nil))
}
