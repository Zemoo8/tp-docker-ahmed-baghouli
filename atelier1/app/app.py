import os
import socket
from flask import Flask

app = Flask(__name__)
VERSION = os.getenv("APP_VERSION", "inconnue")

@app.route("/")
def index():
    return f"Hello depuis le conteneur {socket.gethostname()} (version {VERSION})\n"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
