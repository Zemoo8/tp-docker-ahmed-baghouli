# TP Docker - Ahmed Baghouli (LIM3)

Rendu des deux ateliers Docker du module Virtualisation et Cloud :

- Atelier 1 : construire et publier ses propres images
- Atelier 2 : stockage et réseaux
- Bonus : déployer monapp avec Docker Swarm

Tout a été fait dans ma VM Ubuntu (VirtualBox) avec Docker.

Image publiée sur Docker Hub : https://hub.docker.com/r/zemoo8/monapp

## Contenu du dépôt

```
atelier1/
  app/        -> monapp (Flask), Dockerfile final + .dockerignore
  ping/       -> ENTRYPOINT et CMD
  couches/    -> Dockerfile.trois et Dockerfile.un
  go/         -> build multi-stage avec Go
atelier2/
  compteur-v2-volume/  -> monapp 2.0, compteur dans un volume
  compteur-v3-redis/   -> monapp 3.0, compteur dans Redis
  site/                -> page web pour nginx (bind mount)
bonus-swarm/
  stack.yml   -> monapp 3.0 + Redis sur Swarm
captures/     -> mes captures d'écran
```

---

# Atelier 1 : construire et publier ses images

## 1. Premier Dockerfile (monapp)

C'est une petite appli Flask qui affiche le nom du conteneur et la version.

```bash
cd atelier1/app
docker build -t monapp:1.0 .
docker run -d --name web1 -p 8080:5000 monapp:1.0
curl http://localhost:8080
docker ps
```

J'ai obtenu : « Bonjour depuis le conteneur 7ddcca41de70 (version 1.0) ». Le nom affiché c'est le CONTAINER ID qu'on voit dans `docker ps`.

![monapp](captures/atelier1/01_monapp_run.png)

## 2. EXPOSE n'ouvre pas de port

```bash
docker run -d --name web2 monapp:1.0
docker ps
```

web1 a `0.0.0.0:8080->5000/tcp` mais web2 a seulement `5000/tcp`. Donc EXPOSE sert juste à documenter le port, c'est l'option `-p` qui le publie vraiment.

![expose](captures/atelier1/02_expose.png)

## 3. CMD et ENTRYPOINT (ping)

```dockerfile
FROM alpine:3.20
ENTRYPOINT ["ping", "-c", "3"]
CMD ["127.0.0.1"]
```

```bash
cd atelier1/ping
docker build -t monping .
docker run --rm monping
docker run --rm monping 8.8.8.8
docker run --rm --entrypoint echo monping salut
```

| Commande tapée | Ce qui est exécuté |
|---|---|
| `docker run --rm monping` | `ping -c 3 127.0.0.1` |
| `docker run --rm monping 8.8.8.8` | `ping -c 3 8.8.8.8` (CMD remplacé) |
| `docker run --rm --entrypoint echo monping salut` | `echo salut` (ENTRYPOINT et CMD remplacés) |

![ping](captures/atelier1/03_ping.png)

## 4. Couches et copy-on-write

```bash
docker history monapp:1.0
docker run -d --name cow monapp:1.0
docker exec cow sh -c "echo test > /app/note.txt"
docker diff cow
docker stop cow ; docker start cow
docker exec cow cat /app/note.txt
docker rm -f cow ; docker run --rm monapp:1.0 cat /app/note.txt
```

La couche la plus lourde de mon Dockerfile c'est `RUN pip install` (15,3 Mo). ENV, CMD et EXPOSE font 0 B.

`docker diff` montre `A /app/note.txt`. Après stop/start le fichier est toujours là (même conteneur), mais un nouveau conteneur ne l'a pas : le fichier était dans la couche en écriture du conteneur, l'image n'a pas changé.

![history](captures/atelier1/04_history.png)
![copy on write](captures/atelier1/05_copy_on_write.png)

## 5. Instructions RUN (couches)

```bash
cd atelier1/couches
docker build -f Dockerfile.trois -t couches:trois .
docker build -f Dockerfile.un -t couches:un .
docker images couches
docker history couches:trois
```

couches:trois fait 165 Mo et couches:un 130 Mo. Avec 3 RUN séparés, la liste apt reste dans la couche du `apt-get update`, le `rm -rf` d'après la cache seulement. Avec un seul RUN on supprime la liste avant que la couche soit créée.

![couches](captures/atelier1/06_couches.png)

## 6. Cache et .dockerignore

Au début `COPY . .` était avant `pip install`, donc dès que je change app.py tout pip install est refait :

![cache avant](captures/atelier1/07_cache_avant.png)

J'ai mis `COPY requirements.txt .` avant pip install et le code après, et j'ai ajouté un `.dockerignore` (.git, __pycache__, *.pyc, .env). Il évite d'envoyer des fichiers inutiles ou sensibles dans le build.

![dockerfile et dockerignore](captures/atelier1/08_dockerfile_dockerignore.png)

Maintenant pip install reste en CACHED, seul le dernier COPY est refait (1,3 s) :

![cache après](captures/atelier1/09_cache_apres.png)

Dockerfile final de monapp (version 1.1, avec un utilisateur non root) :

```dockerfile
FROM python:3.12-slim
WORKDIR /app
ENV APP_VERSION=1.1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd --create-home appuser
USER appuser
EXPOSE 5000
CMD ["python", "app.py"]
```

## 7. Build multi-stage (go)

J'ai fait un petit serveur web en Go. La première étape compile le programme, la deuxième part d'une image vide (scratch) et récupère seulement le binaire.

```dockerfile
FROM golang:1.22-alpine AS builder
WORKDIR /src
COPY go.mod main.go ./
RUN CGO_ENABLED=0 go build -o /monappgo .

FROM scratch
ENV APP_VERSION=1.0
COPY --from=builder /monappgo /monappgo
EXPOSE 8080
ENTRYPOINT ["/monappgo"]
```

```bash
cd atelier1/go
docker build -t monappgo:1.0 .
docker images monappgo
docker run -d --name webgo -p 8081:8080 monappgo:1.0
curl http://localhost:8081
```

L'image finale fait seulement 11,1 Mo parce qu'il n'y a ni le compilateur Go ni les sources dedans. `CGO_ENABLED=0` donne un binaire statique, sinon il ne marcherait pas dans scratch (scratch ne contient rien, même pas de shell).

![go](captures/atelier1/10_go_run.png)
![taille go](captures/atelier1/11_go_taille.png)

## 8. Publication sur Docker Hub

```bash
docker login
docker build -t monapp:1.1 .
docker tag monapp:1.1 zemoo8/monapp:1.1
docker images | grep monapp
docker push zemoo8/monapp:1.1
```

monapp:1.1 et zemoo8/monapp:1.1 ont le même IMAGE ID (c1a0bb839b91), docker tag ajoute juste un nom. Certaines couches n'ont pas été envoyées (« Mounted from library/python ») car Docker Hub les a déjà.

![push](captures/atelier1/12_push_dockerhub.png)

Pour tester comme si c'était une autre machine, j'ai supprimé l'image en local et Docker l'a retéléchargée depuis Docker Hub :

```bash
docker rmi zemoo8/monapp:1.1 monapp:1.1
docker run -d --name hub -p 8082:5000 zemoo8/monapp:1.1
curl http://localhost:8082
```

![pull](captures/atelier1/13_pull_dockerhub.png)
![docker hub](captures/atelier1/14_page_dockerhub.png)

---

# Atelier 2 : stockage et réseaux

## Partie 1 : compteur dans un volume

monapp 2.0 compte les visites dans `/data/compteur.txt` et `/data` est branché sur le volume `compteur`.

```bash
cd atelier2/compteur-v2-volume
docker build -t monapp:2.0 .
docker volume create compteur
docker run -d --name web -p 8080:5000 -v compteur:/data monapp:2.0
curl http://localhost:8080
curl http://localhost:8080
docker rm -f web
docker run -d --name web -p 8080:5000 -v compteur:/data monapp:2.0
curl http://localhost:8080
```

Visite 1, visite 2, puis après avoir supprimé et recréé le conteneur : visite 3.

![volume](captures/atelier2/01_volume.png)

Avec un deuxième conteneur web2 sur le même volume (port 8081) j'ai eu « Conteneur bc0b51e8585c (version 2.0) : visite n° 4 ».

![web2](captures/atelier2/02_web2.png)

```bash
docker rm -f web web2
docker volume ls
docker run --rm -v compteur:/data alpine:3.20 cat /data/compteur.txt
```

Le volume existe toujours et alpine affiche 4.

![alpine](captures/atelier2/03_alpine.png)

## Partie 2 : bind mount

```bash
cd atelier2
docker run -d --name site -p 8082:80 -v "${PWD}/site:/usr/share/nginx/html" nginx:alpine
curl http://localhost:8082
sed -i 's/Version 1/Version 2/' site/index.html
curl http://localhost:8082
```

La page passe de Version 1 à Version 2 sans rebuild et sans relancer le conteneur.

![site](captures/atelier2/04_site_v1_v2.png)

Ensuite en lecture seule avec `:ro` :

```bash
docker rm -f site
docker run -d --name site -p 8082:80 -v "${PWD}/site:/usr/share/nginx/html:ro" nginx:alpine
docker exec site touch /usr/share/nginx/html/test.html
```

On obtient « Read-only file system » mais la page s'affiche toujours.

![read only](captures/atelier2/05_readonly.png)

## Partie 3 : réseaux

```bash
docker run -d --name a1 alpine:3.20 sleep 3600
docker exec a1 hostname -i
docker run --rm alpine:3.20 ping -c 2 a1
docker run --rm alpine:3.20 ping -c 2 172.17.0.2
```

L'IP de a1 est 172.17.0.2. Par le nom ça ne marche pas (bad address), par l'IP ça marche.

![réseau par défaut](captures/atelier2/06_reseau_defaut.png)

```bash
docker network create tpnet
docker run -d --name a2 --network tpnet alpine:3.20 sleep 3600
docker run --rm --network tpnet alpine:3.20 ping -c 2 a2
```

Sur tpnet, a2 répond à son nom (172.18.0.2).

![tpnet](captures/atelier2/07_tpnet.png)

## Partie 4 : application + base Redis

monapp 3.0 garde le compteur dans Redis. Les deux conteneurs sont sur le réseau backnet et les données de Redis dans le volume redis-data.

```bash
cd atelier2/compteur-v3-redis
docker build -t monapp:3.0 .
docker network create backnet
docker volume create redis-data
docker run -d --name redis --network backnet -v redis-data:/data redis:7-alpine redis-server --appendonly yes
docker run -d --name web --network backnet -p 8080:5000 -e REDIS_HOST=redis monapp:3.0
docker ps
curl http://localhost:8080
curl http://localhost:8080
```

Dans `docker ps`, web a `0.0.0.0:8080->5000/tcp` alors que redis a juste `6379/tcp`, son port n'est pas publié.

![redis](captures/atelier2/08_redis.png)

J'ai supprimé redis puis je l'ai recréé avec le même volume : le compteur continue à 3.

![redis volume](captures/atelier2/09_redis_volume.png)

Pour aller plus loin, j'ai ajouté un réseau frontnet avec seulement web dessus :

```bash
docker network create frontnet
docker network connect frontnet web
docker run --rm --network frontnet alpine:3.20 wget -qO- http://web:5000
docker run --rm --network frontnet alpine:3.20 ping -c 2 redis
```

Depuis frontnet on voit web mais pas redis (bad address).

![frontnet](captures/atelier2/10_frontnet.png)

Nettoyage :

```bash
docker rm -f web redis
docker network rm backnet frontnet
docker volume rm compteur redis-data
```

## Réponses aux questions

1. compteur.txt est dans le volume `compteur` (monté sur /data). Le volume est géré par Docker en dehors du conteneur, donc `docker rm` ne le supprime pas.
2. Non, web2 a un autre nom (chaque conteneur a son propre ID). Oui le numéro continue parce que les deux utilisent le même volume donc le même fichier.
3. « Supprimer un conteneur ne supprime pas **ses volumes**. Pour effacer le compteur il faudrait taper **docker volume rm compteur**. »
4. Avec un bind mount il n'y a pas de copie, nginx lit directement le dossier site de mon poste. Avec COPY le fichier serait copié dans l'image au build.
5. « Avec :ro, le conteneur peut **lire** les fichiers du dossier, mais il ne peut pas **les modifier ou en créer**. C'est utile pour un serveur web, qui a seulement besoin de **lire** ses pages. »
6. Par le nom non (pas de DNS sur le réseau par défaut), par l'adresse IP oui.
7. Sur un réseau créé avec `docker network create`, Docker a un DNS qui traduit le nom en IP. C'est mieux d'utiliser le nom car l'IP peut changer quand on recrée le conteneur.
8. Avec `-e REDIS_HOST=redis`, et c'est le DNS du réseau backnet qui traduit redis en adresse IP.
9. Avec `--appendonly yes` Redis enregistre ses données dans /data, donc dans le volume redis-data. Le nouveau conteneur utilise le même volume et retrouve les données.
10. Seulement le conteneur web a besoin de parler à Redis. Si on ne publie pas le port, personne de l'extérieur ne peut accéder directement à la base, c'est plus sûr.

Bonus : web est sur frontnet et backnet, redis seulement sur backnet. Les clients passent forcément par l'application et ne touchent jamais la base directement.

---

# Bonus : Docker Swarm

Fichier : `bonus-swarm/stack.yml`

Mes choix :

- un seul nœud (ma VM) qui est manager, ça suffit pour tester
- 3 réplicas de web
- le compteur dans Redis, comme ça les 3 réplicas partagent le même compteur
- 1 seul Redis, placé sur le manager car son volume est local au nœud
- un réseau overlay backnet, et pas de port publié pour Redis
- l'image doit être sur Docker Hub pour que chaque nœud puisse la télécharger

```bash
docker tag monapp:3.0 zemoo8/monapp:3.0
docker push zemoo8/monapp:3.0
IP=$(ip -4 -o addr show enp0s3 | awk '{print $4}' | cut -d/ -f1)
docker swarm init --advertise-addr $IP
docker node ls
cd bonus-swarm
docker stack deploy -c stack.yml monapp
docker stack services monapp
docker service ps monapp_web
```

`docker swarm init` tout seul ne marchait pas car la carte réseau a plusieurs adresses IPv6, j'ai dû donner l'adresse IPv4 avec `--advertise-addr`. J'ai caché le token de `docker swarm join` sur la capture.

![stack](captures/swarm/01_stack.png)

```bash
for i in 1 2 3 4 5 6; do curl -s http://localhost:8080; done
docker service ps monapp_web
```

Les réponses viennent de 3 conteneurs différents à tour de rôle (le routing mesh répartit les requêtes) et le compteur continue de 8 à 13 parce que Redis est partagé.

![répartition](captures/swarm/02_repartition.png)

```bash
docker service scale monapp_web=5
docker rm -f $(docker ps -q -f name=monapp_web | head -n 1)
docker service ps monapp_web --filter desired-state=running
docker service ls
```

Le service passe à 5/5. J'ai supprimé un conteneur à la main et Swarm l'a recréé tout seul (monapp_web.5, « Running 2 seconds ago »).

![scale](captures/swarm/03_scale_reparation.png)

Nettoyage :

```bash
docker stack rm monapp
docker swarm leave --force
```
