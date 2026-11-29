"""T4: misleading links."""
import socket

import pytest

from conftest import upload

EXPECTED = {
    "URL-LOOKALIKE": "securebank.example.account-verify.login-check.docs-share.example",
    "URL-MANY-SUBDOMAINS": "securebank.example.account-verify",
    "URL-AT-SIGN": "@198.51.100.66",
    "URL-IP-HOST": "198.51.100.66",
    "URL-TEXT-HREF-MISMATCH": "unimail-login.example",
    "URL-SHORTENER": "tinyurl.com",
    "URL-SUSPICIOUS-TLD": "docs-share.top",
}


@pytest.fixture
def no_network(monkeypatch):
    """Proves links are never fetched: any connection to a non-loopback host fails the test.

    Loopback (127.0.0.1, ::1, localhost) is allowed because on Windows asyncio's event loop
    connects a local socket pair to itself when the test client starts.
    """
    loopback = {"127.0.0.1", "::1", "localhost"}
    real_create_connection = socket.create_connection
    real_connect = socket.socket.connect

    def _check(address):
        host = address[0] if isinstance(address, tuple) else address
        if host not in loopback:
            raise AssertionError(f"network access attempted during analysis: {address!r}")

    def guarded_create_connection(address, *a, **k):
        _check(address)
        return real_create_connection(address, *a, **k)

    def guarded_connect(self, address):
        _check(address)
        return real_connect(self, address)

    monkeypatch.setattr(socket, "create_connection", guarded_create_connection)
    monkeypatch.setattr(socket.socket, "connect", guarded_connect)


def test_each_misleading_link_technique_is_identified(client_for, record, no_network):
    c = client_for("analyst")
    r = upload(c, "t4_misleading_links.eml")
    res = c.get(f"/api/cases/{r.json()['case_id']}").json()["analysis"]["result"]
    fired = {f["rule_id"]: " ".join(f["evidence"]) for f in res["findings"]}
    for rule, needle in EXPECTED.items():
        record("T4", f"t4_misleading_links.eml — link containing '{needle}'", f"{rule} with that link as evidence",
               f"{rule} {'fired' if rule in fired else 'NOT fired'}", fired.get(rule, "")[:160])
        assert rule in fired, rule
        assert needle in fired[rule], (rule, fired[rule])
    assert res["verdict"] == "phishing"


def test_matching_link_text_is_not_flagged(client_for, record):
    c = client_for("analyst")
    r = upload(c, "t1_legit_statement.eml")
    res = c.get(f"/api/cases/{r.json()['case_id']}").json()["analysis"]["result"]
    links = res["stages"]["urls"]["links"]
    record("T4", "t1_legit_statement.eml — <a href=https://www.securebank.example/...>www.securebank.example/...</a>",
           "no link features (negative control)", f"features {[l['features'] for l in links]}", f"{len(links)} links")
    assert all(not l["features"] for l in links)
