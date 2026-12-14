import os
import socket
from flask import Flask

app = Flask(__name__)
VERSION = os.getenv("APP_VERSION", "inconnue")
FICHIER = "/data/compteur.txt"

def incrementer():
    n = 0
    if os.path.exists(FICHIER):
        with open(FICHIER) as f:
            n = int(f.read() or 0)
    n += 1
    with open(FICHIER, "w") as f:
        f.write(str(n))
    return n

@app.route("/")
def index():
    n = incrementer()
    return f"Conteneur {socket.gethostname()} (version {VERSION}) : visite n° {n}\n"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
