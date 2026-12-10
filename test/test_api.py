import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base, get_db
from main import app

SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///:memory:"

test_engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine,
)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_and_teardown_db():
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


def get_auth_headers(
    username: str = "testuser",
    email: str = "test@example.com",
    password: str = "secret123",
) -> dict:
    client.post(
        "/auth/register",
        json={"username": username, "email": email, "password": password},
    )
    login_response = client.post(
        "/auth/login",
        data={"username": username, "password": password},
    )
    token = login_response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_register_and_login():
    reg_res = client.post(
        "/auth/register",
        json={
            "username": "anik",
            "email": "anik@example.com",
            "password": "password123",
        },
    )
    assert reg_res.status_code == 201
    reg_data = reg_res.json()
    assert reg_data["username"] == "anik"
    assert reg_data["email"] == "anik@example.com"
    assert "hashed_password" not in reg_data

    login_res = client.post(
        "/auth/login",
        data={"username": "anik", "password": "password123"},
    )
    assert login_res.status_code == 200
    login_data = login_res.json()
    assert "access_token" in login_data
    assert login_data["token_type"] == "bearer"


def test_unauthorized_access_blocked():
    response = client.get("/transactions")
    assert response.status_code == 401


def test_create_transaction_and_validation():
    headers = get_auth_headers()

    valid_res = client.post(
        "/transactions",
        json={
            "title": "Lunch",
            "amount": 250.0,
            "type": "expense",
            "category": "Food",
        },
        headers=headers,
    )
    assert valid_res.status_code == 201
    data = valid_res.json()
    assert data["title"] == "Lunch"
    assert data["amount"] == 250.0
    assert data["type"] == "expense"
    assert data["category"] == "Food"
    assert "id" in data

    bad_amount_res = client.post(
        "/transactions",
        json={
            "title": "Negative Cost",
            "amount": -50.0,
            "type": "expense",
            "category": "Food",
        },
        headers=headers,
    )
    assert bad_amount_res.status_code == 422

    bad_type_res = client.post(
        "/transactions",
        json={
            "title": "Invalid Type",
            "amount": 100.0,
            "type": "transfer",
            "category": "Bank",
        },
        headers=headers,
    )
    assert bad_type_res.status_code == 422


def test_get_and_filter_transactions():
    headers = get_auth_headers()

    sample_data = [
        {"title": "Coffee", "amount": 150.0, "type": "expense", "category": "Food"},
        {"title": "Dinner", "amount": 800.0, "type": "expense", "category": "Food"},
        {
            "title": "Monthly Salary",
            "amount": 50000.0,
            "type": "income",
            "category": "Salary",
        },
    ]
    for item in sample_data:
        res = client.post("/transactions", json=item, headers=headers)
        assert res.status_code == 201

    all_res = client.get("/transactions", headers=headers)
    assert all_res.status_code == 200
    assert len(all_res.json()) == 3

    filter_res = client.get(
        "/transactions/filter",
        params={
            "type": "expense",
            "category": "food",
            "minimum_amount": 100,
            "maximum_amount": 500,
        },
        headers=headers,
    )
    assert filter_res.status_code == 200
    filtered = filter_res.json()
    assert len(filtered) == 1
    assert filtered[0]["title"] == "Coffee"


def test_update_and_delete_transaction():
    headers = get_auth_headers()

    create_res = client.post(
        "/transactions",
        json={
            "title": "Bus Fare",
            "amount": 60.0,
            "type": "expense",
            "category": "Transport",
        },
        headers=headers,
    )
    tx_id = create_res.json()["id"]

    update_res = client.put(
        f"/transactions/{tx_id}",
        json={"title": "Uber Ride", "amount": 220.0},
        headers=headers,
    )
    assert update_res.status_code == 200
    updated = update_res.json()
    assert updated["title"] == "Uber Ride"
    assert updated["amount"] == 220.0
    assert updated["category"] == "Transport"

    delete_res = client.delete(f"/transactions/{tx_id}", headers=headers)
    assert delete_res.status_code == 200

    missing_res = client.get(f"/transactions/{tx_id}", headers=headers)
    assert missing_res.status_code == 404


def test_user_cannot_access_another_users_transaction():
    user_a_headers = get_auth_headers("user_a", "a@example.com", "password123")
    user_b_headers = get_auth_headers("user_b", "b@example.com", "password123")

    create_res = client.post(
        "/transactions",
        json={
            "title": "Private Bonus",
            "amount": 1000.0,
            "type": "income",
            "category": "Work",
        },
        headers=user_a_headers,
    )
    tx_id = create_res.json()["id"]

    assert (
        client.get(f"/transactions/{tx_id}", headers=user_b_headers).status_code == 404
    )
    assert (
        client.put(
            f"/transactions/{tx_id}", json={"amount": 1.0}, headers=user_b_headers
        ).status_code
        == 404
    )
    assert (
        client.delete(f"/transactions/{tx_id}", headers=user_b_headers).status_code
        == 404
    )
