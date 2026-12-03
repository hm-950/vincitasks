"""Non-régression du DAST (TP 4) : en-têtes exigés par ZAP sur toutes les routes."""
import pytest

ATTENDUS = {
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": (
        "default-src 'none'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'"
    ),
    "Cache-Control": "no-store",
    "Cross-Origin-Resource-Policy": "same-origin",
}


@pytest.mark.parametrize(
    "methode, url, corps",
    [
        ("get", "/health", None),
        ("get", "/tasks", None),
        ("post", "/tasks", {"title": "Tâche"}),
        ("get", "/tasks/search?q=CI", None),
        ("post", "/tasks", {}),  # 400 : les erreurs aussi
        ("get", "/inexistant", None),  # 404 : URL visitées par l'araignée de ZAP
    ],
)
def test_en_tetes_de_securite(client, methode, url, corps):
    appel = getattr(client, methode)
    resp = appel(url) if corps is None else appel(url, json=corps)
    for nom, valeur in ATTENDUS.items():
        assert resp.headers.get(nom) == valeur, f"{nom} absent ou incorrect sur {url}"


# Directives CSP sans repli sur default-src (contrôlées par ZAP 10055).
# Ajouté après l'échec du DAST du 03/12 : base-uri manquait.
DIRECTIVES_SANS_REPLI = ["frame-ancestors", "form-action", "base-uri"]


@pytest.mark.parametrize("directive", DIRECTIVES_SANS_REPLI)
def test_csp_directives_sans_repli(client, directive):
    csp = client.get("/health").headers["Content-Security-Policy"]
    assert f"{directive} 'none'" in csp
