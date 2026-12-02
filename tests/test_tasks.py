def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ok"


def test_create_and_list(client):
    resp = client.post("/tasks", json={"title": "Écrire le pipeline"})
    assert resp.status_code == 201
    assert resp.get_json()["done"] is False
    tasks = client.get("/tasks").get_json()
    assert [t["title"] for t in tasks] == ["Écrire le pipeline"]


def test_title_required(client):
    resp = client.post("/tasks", json={"title": "  "})
    assert resp.status_code == 400


def test_complete_task(client):
    task_id = client.post("/tasks", json={"title": "Relire la PR"}).get_json()["id"]
    resp = client.post(f"/tasks/{task_id}/done")
    assert resp.status_code == 200
    assert resp.get_json()["done"] is True


def test_unknown_task(client):
    assert client.get("/tasks/999").status_code == 404


def test_search(client):
    client.post("/tasks", json={"title": "Configurer la CI"})
    client.post("/tasks", json={"title": "Déployer en recette"})
    titles = [t["title"] for t in client.get("/tasks/search?q=CI").get_json()]
    assert titles == ["Configurer la CI"]


def test_priorite_par_defaut(client):
    resp = client.post("/tasks", json={"title": "Ranger le backlog"})
    assert resp.status_code == 201
    assert resp.get_json()["priority"] == "normale"


def test_priorite_valide(client):
    resp = client.post("/tasks", json={"title": "Corriger la prod", "priority": "haute"})
    assert resp.status_code == 201
    assert resp.get_json()["priority"] == "haute"


def test_priorite_invalide(client):
    resp = client.post("/tasks", json={"title": "Tâche douteuse", "priority": "urgente"})
    assert resp.status_code == 400


def test_recherche_injection_sql(client):
    client.post("/tasks", json={"title": "Configurer la CI"})
    client.post("/tasks", json={"title": "Déployer en recette"})
    # Avant correction, cette saisie renvoyait toutes les tâches
    resp = client.get("/tasks/search", query_string={"q": "%' OR 1=1 --"})
    assert resp.status_code == 200
    assert resp.get_json() == []


def test_import_yaml(client):
    resp = client.post("/tasks/import", data="- Tâche A\n- Tâche B\n")
    assert resp.status_code == 201
    assert resp.get_json()["imported"] == 2


def test_import_yaml_objet_python_refuse(client):
    # Avant correction, yaml.Loader aurait exécuté os.system
    charge = "!!python/object/apply:os.system ['echo pirate']"
    resp = client.post("/tasks/import", data=charge)
    assert resp.status_code == 400
    assert client.get("/tasks").get_json() == []
