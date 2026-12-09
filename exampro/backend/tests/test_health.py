def test_health_ok(client):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok", "database": "ok"}


def test_unknown_route_uses_error_shape(client):
    res = client.get("/api/v1/does-not-exist")
    assert res.status_code == 404
    assert res.json() == {"detail": "Not Found", "code": "NOT_FOUND"}


def test_root_redirects_to_docs(client):
    res = client.get("/", follow_redirects=False)
    assert res.status_code == 307
    assert res.headers["location"] == "/docs"


def test_cors_allows_localhost_and_dev_tunnel(client):
    for origin in ("http://localhost:3000", "https://2fspjx2r-3000.euw.devtunnels.ms"):
        res = client.options(
            "/api/v1/health",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "authorization,x-tunnel-skip-antiphishing-page",
            },
        )
        assert res.status_code == 200
        assert res.headers["access-control-allow-origin"] == origin


def test_cors_rejects_unknown_origin(client):
    res = client.options(
        "/api/v1/health",
        headers={"Origin": "https://evil.example.com", "Access-Control-Request-Method": "GET"},
    )
    assert res.status_code == 400
    assert "access-control-allow-origin" not in res.headers
