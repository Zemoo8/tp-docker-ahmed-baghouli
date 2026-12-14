import os
import socket
import redis
from flask import Flask

app = Flask(__name__)
VERSION = os.getenv("APP_VERSION", "inconnue")
base = redis.Redis(host=os.getenv("REDIS_HOST", "localhost"), port=6379,
                   socket_connect_timeout=2)

@app.route("/")
def index():
    try:
        n = base.incr("visites")
    except redis.exceptions.RedisError:
        return "Base Redis injoignable\n", 503
    return f"Conteneur {socket.gethostname()} (version {VERSION}) : visite n° {n}\n"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
