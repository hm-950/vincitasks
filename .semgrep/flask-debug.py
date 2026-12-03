"""Cas de test de la regle vincitasks-flask-debug-interdit (semgrep --test .semgrep/)."""
from flask import Flask

app = Flask(__name__)


def cas_interdits():
    # ruleid: vincitasks-flask-debug-interdit
    app.run(host="127.0.0.1", port=8000, debug=True)
    # ruleid: vincitasks-flask-debug-interdit
    app.debug = True
    # ruleid: vincitasks-flask-debug-interdit
    app.config["DEBUG"] = True
    # ruleid: vincitasks-flask-debug-interdit
    app.config.update(TESTING=False, DEBUG=True)


def cas_autorises():
    # ok: vincitasks-flask-debug-interdit
    app.run(host="127.0.0.1", port=8000)
    # ok: vincitasks-flask-debug-interdit
    app.run(debug=False)
    # ok: vincitasks-flask-debug-interdit
    app.config["DEBUG"] = False
