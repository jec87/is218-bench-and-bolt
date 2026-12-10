import pytest
from app import app
from database import migrate, get_connection
from werkzeug.security import generate_password_hash


@pytest.fixture
def client(tmp_path, monkeypatch):
    import database
    monkeypatch.setattr(
        database, "DATABASE",
        str(tmp_path / "test_repairs.db")
    )
    migrate()
    monkeypatch.setitem(app.config, "TESTING", True)

    with get_connection() as db:
        db.execute(
            "INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
            ("Test Staff", "stafftest",
             generate_password_hash("testpassword123"), "admin")
        )

    with app.test_client() as client:
        yield client


def post(client, path, data):
    with client.session_transaction() as session:
        session.setdefault("csrf", "test-token")
        token = session["csrf"]

    return client.post(path, data={**data, "csrf": token})


def customer(client, username="testcustomer"):
    response = post(client, "/register", {
        "name": "Test Rider",
        "email": username,
        "password": "testpassword123",
        "confirm_password": "testpassword123"
    })
    assert response.status_code == 302

    response = post(client, "/login/customer", {
        "email": username,
        "password": "testpassword123"
    })
    assert response.status_code == 302


def staff(client):
    response = post(client, "/login/admin", {
        "email": "stafftest",
        "password": "testpassword123"
    })
    assert response.status_code == 302


def repair(client, **changes):
    data = {
        "rider": "Test Rider",
        "bike_type": "city",
        "problem": "Flat tire",
        "preferred_day": "2026-12-15",
        "service": "Flat tire / tire issue",
        "preferred_payment": "Card"
    }
    data.update(changes)
    return post(client, "/submit", data)


def test_home_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Good rides." in response.data


def test_customer_login(client):
    customer(client)
    assert client.get("/dashboard").status_code == 200


def test_staff_login(client):
    staff(client)
    assert client.get("/queue").status_code == 200


def test_valid_repair_request(client):
    customer(client)
    assert repair(client).status_code == 302

    with get_connection() as db:
        row = db.execute("SELECT * FROM repairs").fetchone()
        assert row["rider"] == "Test Rider"
        assert row["status"] == "Pending review"
        assert row["preferred_payment"] == "Card"


@pytest.mark.parametrize("changes", [
    {"problem": ""},
    {"bike_type": "motorcycle"},
    {"problem": "A" * 241},
    {"preferred_payment": ""},
    {"service": "Invalid service"}
])
def test_invalid_repair(client, changes):
    customer(client)
    assert repair(client, **changes).status_code == 400


def test_status_changes(client):
    customer(client)
    assert repair(client).status_code == 302
    staff(client)

    for status in ["Accepted", "In progress", "Completed"]:
        response = post(client, "/repair/1/status", {
            "status": status
        })
        assert response.status_code == 302

    with get_connection() as db:
        row = db.execute("SELECT * FROM repairs").fetchone()
        assert row["status"] == "Completed"


def test_invalid_status_change(client):
    customer(client)
    assert repair(client).status_code == 302
    staff(client)

    assert post(client, "/repair/1/status", {
        "status": "Completed"
    }).status_code == 400


def test_declined_cannot_reopen(client):
    customer(client)
    assert repair(client).status_code == 302
    staff(client)

    assert post(client, "/repair/1/status", {
        "status": "Declined"
    }).status_code == 302

    assert post(client, "/repair/1/status", {
        "status": "Accepted"
    }).status_code == 400


def test_customer_cannot_change_status(client):
    customer(client)
    assert repair(client).status_code == 302

    assert post(client, "/repair/1/status", {
        "status": "Accepted"
    }).status_code == 403


def test_repair_privacy(client):
    customer(client)
    assert repair(client).status_code == 302
    customer(client, "secondcustomer")

    assert client.get("/repair/1").status_code == 404


@pytest.mark.parametrize("method", ["Card", "Cash"])
def test_payment_and_earnings(client, method):
    customer(client)
    assert repair(client).status_code == 302
    staff(client)

    for status in ["Accepted", "Completed"]:
        assert post(client, "/repair/1/status", {
            "status": status
        }).status_code == 302

    assert post(client, "/repair/1/payment", {
        "method": method,
        "amount": "27.50"
    }).status_code == 302

    with get_connection() as db:
        row = db.execute("SELECT * FROM repairs").fetchone()
        assert row["paid_amount"] == 2750
        assert row["payment_method"] == method

    assert client.get("/analytics").status_code == 200


def test_csrf_protection(client):
    customer(client)
    assert client.post("/submit", data={}).status_code == 400


def test_logout(client):
    customer(client)
    assert post(client, "/logout", {}).status_code == 302
    assert client.get("/dashboard").status_code == 302
