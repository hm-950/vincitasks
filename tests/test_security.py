"""Tests de non-régression des failles relevées par bandit et Semgrep (TP 3B).

Chaque test échoue sur le code d'avant correction et passe sur le code corrigé.
"""
import ast
from pathlib import Path

WSGI = Path(__file__).resolve().parent.parent / "wsgi.py"


def _appel_app_run():
    arbre = ast.parse(WSGI.read_text(encoding="utf-8"))
    for noeud in ast.walk(arbre):
        if (
            isinstance(noeud, ast.Call)
            and isinstance(noeud.func, ast.Attribute)
            and noeud.func.attr == "run"
        ):
            return {k.arg: ast.literal_eval(k.value) for k in noeud.keywords}
    return {}


def test_recherche_injection_sql(client):
    # B608 / tainted-sql-string : la saisie ne doit jamais devenir du SQL
    client.post("/tasks", json={"title": "Configurer la CI"})
    client.post("/tasks", json={"title": "Déployer en recette"})
    resp = client.get("/tasks/search", query_string={"q": "' OR '1'='1"})
    assert resp.status_code == 200
    assert resp.get_json() == []


def test_recherche_normale_toujours_fonctionnelle(client):
    client.post("/tasks", json={"title": "Configurer la CI"})
    titres = [t["title"] for t in client.get("/tasks/search?q=CI").get_json()]
    assert titres == ["Configurer la CI"]


def test_import_yaml_objet_python_refuse(client):
    # B506 / avoid-pyyaml-load : un tag Python ne doit pas être instancié
    charge = "!!python/object/apply:os.system ['echo pirate']"
    resp = client.post("/tasks/import", data=charge)
    assert resp.status_code == 400
    assert client.get("/tasks").get_json() == []


def test_import_yaml_valide(client):
    resp = client.post("/tasks/import", data="- Tâche A\n- Tâche B\n")
    assert resp.status_code == 201
    assert resp.get_json()["imported"] == 2


def test_serveur_dev_sans_debug():
    # B104 / avoid_app_run_with_bad_host : pas de mode debug
    assert _appel_app_run().get("debug") is not True


def test_serveur_dev_pas_toutes_interfaces():
    assert _appel_app_run().get("host") != "0.0.0.0"
