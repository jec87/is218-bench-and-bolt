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


def history(repair_id=1):
    with get_connection() as db:
        return [tuple(r) for r in db.execute(
            "SELECT from_status, to_status FROM status_history "
            "WHERE repair_id=? ORDER BY id", (repair_id,)
        )]


def test_new_request_starts_history(client):
    customer(client)
    assert repair(client).status_code == 302
    assert history() == [(None, "Pending review")]


def test_each_status_change_is_saved_to_history(client):
    customer(client)
    assert repair(client).status_code == 302
    staff(client)

    for status in ["Accepted", "In progress", "Completed"]:
        post(client, "/repair/1/status", {"status": status})

    assert history() == [
        (None, "Pending review"),
        ("Pending review", "Accepted"),
        ("Accepted", "In progress"),
        ("In progress", "Completed"),
    ]
    with get_connection() as db:
        who = db.execute(
            "SELECT DISTINCT u.role FROM status_history h "
            "JOIN users u ON u.id = h.changed_by WHERE h.from_status IS NOT NULL"
        ).fetchall()
        assert [r["role"] for r in who] == ["admin"]


def test_rejected_change_adds_no_history(client):
    customer(client)
    assert repair(client).status_code == 302
    staff(client)

    assert post(client, "/repair/1/status", {
        "status": "Completed"
    }).status_code == 400
    assert history() == [(None, "Pending review")]


def test_history_shows_on_detail_page(client):
    customer(client)
    assert repair(client).status_code == 302
    staff(client)
    post(client, "/repair/1/status", {"status": "Accepted"})

    page = client.get("/repair/1").get_data(as_text=True)
    assert "Status history" in page
    assert "Pending review → Accepted" in page


def buttons(client, repair_id=1):
    import re
    page = client.get(f"/repair/{repair_id}").get_data(as_text=True)
    return re.findall(r'<button name="status" value="([^"]+)"', page)


def test_status_buttons_match_server_rules(client):
    # The buttons a coordinator sees must be exactly the changes the server allows.
    from app import STATUS_RULES
    customer(client)
    assert repair(client).status_code == 302
    staff(client)

    path = ["Accepted", "In progress", "Completed"]
    for next_status in path + [None]:
        status = get_connection().execute(
            "SELECT status FROM repairs WHERE id=1").fetchone()["status"]
        assert buttons(client) == list(STATUS_RULES.get(status, ()))
        if next_status:
            post(client, "/repair/1/status", {"status": next_status})


def test_required_fields_are_marked_before_submitting(client):
    # Peer review: show which fields are required up front, not only after a blank submit.
    customer(client)
    page = client.get("/request").get_data(as_text=True)
    assert page.count('<span class="req" aria-hidden="true">*</span>') == 6  # 5 fields + the "* Required" note
    assert "Required" in page
    for label in ["Rider name", "Bike type", "Type of repair", "Repair description", "Payment method"]:
        assert label + ' <span class="req"' in page
