"""Zugriff im Heimnetz (N04): Schutz aller Endpunkte, Anmelden, Sperre, Sitzungen, Herkunft, Passwort-Befehl."""

import re
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text

from app.config import Settings
from app.db.models import LoginSession, utc_now
from app.db.repositories.events import EventRepository
from app.features.auth import command
from app.features.auth.service import AuthService, LoginLockedError, WrongPasswordError
from app.main import create_app
from app.web.access import PUBLIC, SESSION_COOKIE

SECRET = "erfundenes-Prüfwort"
PHONE = ("192.168.1.20", 50000)
LAN = "http://192.168.1.5:8001"


@pytest.fixture
def ui(tmp_path):
    folder = tmp_path / "dist"
    (folder / "assets").mkdir(parents=True)
    (folder / "index.html").write_text("<title>PaperMind</title>", encoding="utf-8")
    (folder / "assets" / "app.js").write_text("start()", encoding="utf-8")
    return folder


@pytest.fixture
def app(settings, client, ui):
    """App mit eigener Oberfläche. ``client`` hat Paperless schon vorbereitet."""
    return create_app(settings.model_copy(update={"frontend_dist": ui}))


@pytest.fixture
def phone(app):
    """Gerät im Heimnetz, noch ohne Anmeldung. Ein Passwort ist gesetzt."""
    with TestClient(app, base_url=LAN, client=PHONE) as test_client:
        app.state.auth_service.set_password(SECRET)
        yield test_client


def login(client, password=SECRET):
    return client.post("/api/auth/login", json={"password": password})


def all_routes(routes):
    """Alle Endpunkte mit ihren Methoden, auch die in eingebundenen Routern."""
    for route in routes:
        if hasattr(route, "effective_candidates"):
            yield from all_routes(route.effective_candidates())
        else:
            yield route.path, sorted(getattr(route, "methods", None) or [])


def fill(path):
    return re.sub(r"{[^}]+}", "1", path)


def protected(pairs):
    """Ohne die Ausnahmen, die ``test_liste_der_ausnahmen_ist_kurz`` festhält."""
    return {
        (method, path)
        for method, path in pairs
        if not any(method == allowed and pattern.fullmatch(fill(path)) for allowed, pattern in PUBLIC)
    }


def test_kein_endpunkt_antwortet_ohne_anmeldung(phone, app):
    # Ohne Pfad ist nur die Oberfläche eingehängt, sie nimmt nichts unter /api an
    checked = protected((method, path) for path, methods in all_routes(app.routes) if path for method in methods)
    # Der Durchlauf hat wirklich alles gefunden: jede Adresse der Beschreibung und die ohne Beschreibung
    described = protected(
        (method.upper(), path) for path, methods in app.openapi()["paths"].items() for method in methods
    )
    assert len(described) > 30
    assert checked >= described | {("GET", "/api/docs"), ("GET", "/api/openapi.json")}
    assert checked >= {("GET", "/api/documents/{document_id}/file"), ("GET", "/api/documents/{document_id}/thumb")}

    for method, path in sorted(checked):
        assert path.startswith("/api/"), f"{path} liegt außerhalb von /api und wäre ungeschützt"
        response = phone.request(method, fill(path))
        assert response.status_code == 401, f"{method} {path}"
        if method != "HEAD":
            assert response.json() == {"detail": "Bitte anmelden.", "code": "login_required"}


def test_liste_der_ausnahmen_ist_kurz():
    """Eine neue Ausnahme entscheidet der Mensch, darum steht die Liste hier noch einmal."""
    assert [(method, pattern.pattern) for method, pattern in PUBLIC] == [
        ("GET", r"/api/auth/status"),
        ("POST", r"/api/auth/login"),
        ("GET", r"/api/calendar/feed/[^/]+\.ics"),
    ]


@pytest.mark.parametrize("path", ["/api", "/api/neu", "/api/calendar/feed/a/b.ics", "/api/calendar", "/x/api/tasks"])
def test_auch_unbekanntes_unter_api_verlangt_die_anmeldung(phone, path):
    assert phone.get(path).status_code == 401


def test_abo_link_ist_ohne_anmeldung_erreichbar(phone, app):
    """Nur mit dem richtigen Schlüssel, und der Link selbst bleibt hinter der Anmeldung."""
    with app.state.session_factory() as session:
        path = f"/api/calendar/feed/{EventRepository(session).feed_key()}.ics"
    assert phone.get(path).text.startswith("BEGIN:VCALENDAR")
    assert phone.get("/api/calendar/feed/geheim.ics").status_code == 404
    assert phone.post(path).status_code == 401
    assert phone.get("/api/calendar/feed").status_code == 401
    assert protected({("GET", "/api/calendar/feed/{key}.ics")}) == set()


def test_mit_passwort_gilt_die_anmeldung_auch_auf_diesem_rechner(client):
    client.app.state.auth_service.set_password(SECRET)
    assert client.get("/api/tasks").status_code == 401


def test_anmelden_und_abmelden(phone):
    assert phone.get("/api/auth/status").json() == {"password_set": True, "logged_in": False}
    response = login(phone)
    assert response.status_code == 200
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=strict" in cookie
    assert "max-age=2592000" in cookie
    assert "secure" not in cookie
    assert phone.get("/api/tasks").status_code == 200

    key = phone.cookies[SESSION_COOKIE]
    assert phone.post("/api/auth/logout").status_code == 204
    # Auch ein kopierter Schlüssel gilt nach dem Abmelden nicht mehr
    phone.cookies.set(SESSION_COOKIE, key)
    assert phone.get("/api/tasks").status_code == 401


def test_datenbank_kennt_weder_passwort_noch_schluessel(phone, app):
    login(phone)
    with app.state.session_factory() as session:
        stored = session.execute(text("SELECT hash FROM passwort")).scalar_one()
        key_hash = session.scalars(select(LoginSession.key_hash)).one()
    assert stored.startswith("scrypt$")
    assert SECRET not in stored
    assert phone.cookies[SESSION_COOKIE] not in key_hash


def test_neues_passwort_beendet_alle_sitzungen(phone, app):
    login(phone)
    app.state.auth_service.set_password("ein-anderes-Wort")
    assert phone.get("/api/tasks").status_code == 401
    assert login(phone).status_code == 401
    assert login(phone, "ein-anderes-Wort").status_code == 200


def test_falsches_passwort_und_sperre_als_antwort(phone):
    for _ in range(5):
        response = login(phone, "falsch")
        assert (response.status_code, response.json()["code"]) == (401, "wrong_password")
    response = login(phone)
    assert (response.status_code, response.json()["code"]) == (429, "login_locked")
    assert "Sekunden" in response.json()["detail"]


@pytest.fixture
def timed(parts):
    """Dienst mit einstellbarer Uhr: ``service, clock``."""
    clock = {"seconds": 0.0, "start": utc_now()}
    service = AuthService(
        parts[0],
        now=lambda: clock["start"] + timedelta(seconds=clock["seconds"]),
        clock=lambda: clock["seconds"],
    )
    service.set_password(SECRET)
    return service, clock


def fail(service, times):
    for _ in range(times):
        with pytest.raises(WrongPasswordError):
            service.login("falsch")


def test_sperre_endet_nach_einer_minute(timed):
    service, clock = timed
    fail(service, 5)
    clock["seconds"] = 59
    with pytest.raises(LoginLockedError):
        service.login(SECRET)
    clock["seconds"] = 61
    assert service.login(SECRET)


def test_alte_fehlversuche_zaehlen_nicht(timed):
    service, clock = timed
    fail(service, 4)
    clock["seconds"] = 16 * 60
    fail(service, 4)
    assert service.login(SECRET)


def test_sitzung_gilt_30_tage(timed):
    service, clock = timed
    key = service.login(SECRET)
    clock["seconds"] = 30 * 86400 - 1
    assert service.access(key).logged_in
    clock["seconds"] = 30 * 86400
    assert not service.access(key).logged_in


@pytest.mark.parametrize(
    ("base_url", "address", "headers"),
    [
        (LAN, PHONE, {}),
        # Gefälschter Host-Kopf eines Geräts im Netz
        ("http://127.0.0.1:8001", PHONE, {}),
        # Fremde Seite, deren Name auf 127.0.0.1 zeigt
        ("http://fremd.example:8001", ("127.0.0.1", 50000), {}),
        # Offener Vermittler auf diesem Rechner
        (LAN, ("127.0.0.1", 50000), {}),
        ("http://127.0.0.1:8001", ("127.0.0.1", 50000), {"X-Forwarded-For": "127.0.0.1"}),
        ("http://127.0.0.1:8001", PHONE, {"X-Forwarded-For": "127.0.0.1"}),
    ],
)
def test_ohne_passwort_antwortet_das_backend_nur_diesem_rechner(app, base_url, address, headers):
    with TestClient(app, base_url=base_url, client=address, headers=headers) as remote:
        for path in ("/api/tasks", "/api/auth/status", "/api/calendar/feed/x.ics", "/"):
            response = remote.get(path)
            assert (response.status_code, response.json()["code"]) == (403, "local_only"), path


@pytest.mark.parametrize("base_url", ["http://127.0.0.1:5174", "http://localhost:8001", "http://[::1]:8001"])
def test_ohne_passwort_braucht_dieser_rechner_keine_anmeldung(app, base_url):
    with TestClient(app, base_url=base_url, client=("::1", 50000)) as local:
        assert local.get("/api/tasks").status_code == 200
        assert local.get("/api/auth/status").json() == {"password_set": False, "logged_in": False}
        assert login(local).json()["code"] == "no_password_set"


@pytest.mark.parametrize("origin", ["http://fremd.example", "null", "http://127.0.0.1:5173"])
def test_schreiben_von_fremden_seiten_wird_abgelehnt(client, origin):
    response = client.post("/api/tasks", json={"description": "x"}, headers={"Origin": origin})
    assert (response.status_code, response.json()["code"]) == (403, "foreign_origin")
    assert client.get("/api/tasks").json() == []


def test_schreiben_von_der_eigenen_seite_geht(client):
    response = client.post("/api/tasks", json={"description": "x"}, headers={"Origin": "http://127.0.0.1"})
    assert response.status_code == 201


def test_backend_liefert_die_gebaute_oberflaeche(phone):
    """Ohne Anmeldung sichtbar, denn darin steckt die Anmeldeseite."""
    assert "PaperMind" in phone.get("/").text
    page = phone.get("/dokumente/4")
    assert "PaperMind" in page.text
    assert page.headers["cache-control"] == "no-cache"
    assert phone.get("/assets/app.js").text == "start()"
    assert phone.get("/assets/fehlt.js").status_code == 404
    assert phone.get("/..%2f..%2fconftest.py").status_code == 404


def test_ohne_gebaute_oberflaeche_steht_da_was_zu_tun_ist(settings, client, tmp_path):
    with TestClient(create_app(settings.model_copy(update={"frontend_dist": tmp_path / "fehlt"}))) as local:
        response = local.get("/")
    assert response.status_code == 404
    assert "run build" in response.json()["detail"]


@pytest.fixture
def run(monkeypatch, tmp_path, capsys):
    """Führt den Passwort-Befehl mit eigener Datenbank und vorgegebenen Eingaben aus."""
    settings = Settings(_env_file=None, database_url=f"sqlite:///{tmp_path / 'befehl.db'}")
    monkeypatch.setattr(command, "get_settings", lambda: settings)

    def call(*arguments, typed=()):
        answers = iter(typed)
        monkeypatch.setattr(command.getpass, "getpass", lambda _: next(answers))
        code = command.main(list(arguments))
        output = capsys.readouterr()
        return code, output.out.strip() or output.err.strip()

    return call


def test_befehl_setzt_prueft_und_entfernt_das_passwort(run):
    assert run("pruefen")[0] == 1
    assert run("sitzung") == (0, "")
    assert run(typed=[SECRET, "vertippt"])[0] == 1
    assert run(typed=["kurz", "kurz"]) == (1, "Das Passwort braucht mindestens 8 Zeichen.")
    assert run("pruefen")[0] == 1
    assert run(typed=[SECRET, SECRET])[0] == 0
    assert run("pruefen")[0] == 0
    assert len(run("sitzung")[1]) > 30
    assert run("entfernen")[0] == 0
    assert run("pruefen")[0] == 1
