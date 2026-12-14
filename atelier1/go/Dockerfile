# Étape 1 : compiler le programme Go dans une image qui contient le compilateur
FROM golang:1.22-alpine AS builder
WORKDIR /src
COPY go.mod main.go ./
# CGO_ENABLED=0 : binaire statique, qui ne dépend d'aucune bibliothèque du système
RUN CGO_ENABLED=0 go build -o /monappgo .

# Étape 2 : image finale vide, qui ne reçoit que le binaire compilé
FROM scratch
ENV APP_VERSION=1.0
COPY --from=builder /monappgo /monappgo
EXPOSE 8080
ENTRYPOINT ["/monappgo"]
