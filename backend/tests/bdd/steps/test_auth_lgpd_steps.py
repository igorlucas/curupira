from fastapi.testclient import TestClient
from pytest_bdd import given, scenarios, then, when

from tests.integration.test_auth_privacy_endpoints import _build_client

scenarios("../features/auth_lgpd.feature")


@given("que a API de autenticação está disponível", target_fixture="client")
def given_auth_api() -> TestClient:
    return _build_client()


@when(
    "tento me cadastrar sem aceitar a política de privacidade",
    target_fixture="register_response",
)
def when_register_without_consent(client: TestClient):
    return client.post(
        "/api/v1/auth/register",
        json={
            "name": "Produtor Teste",
            "email": "produtor@fazenda.com",
            "password": "Password123",
            "lgpd_consent": False,
        },
    )


@then("o cadastro deve ser recusado com código 422")
def then_register_rejected(register_response) -> None:
    assert register_response.status_code == 422


@given(
    "que sou um usuário cadastrado com consentimento LGPD e autenticado",
    target_fixture="auth_ctx",
)
def given_authenticated_user() -> dict:
    client = _build_client()
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Produtor Teste",
            "email": "titular@fazenda.com",
            "password": "Password123",
            "lgpd_consent": True,
        },
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "titular@fazenda.com", "password": "Password123"},
    )
    token = login.json()["access_token"]
    return {"client": client, "headers": {"Authorization": f"Bearer {token}"}}


@when("solicito a exportação dos meus dados pessoais", target_fixture="export_response")
def when_export_data(auth_ctx: dict):
    return auth_ctx["client"].get("/api/v1/privacy/export", headers=auth_ctx["headers"])


@then("recebo meus dados cadastrais com código 200")
def then_export_ok(export_response) -> None:
    assert export_response.status_code == 200
    assert export_response.json()["user"]["email"] == "titular@fazenda.com"


@when("solicito a exclusão da minha conta", target_fixture="delete_response")
def when_delete_account(auth_ctx: dict):
    return auth_ctx["client"].delete("/api/v1/privacy/account", headers=auth_ctx["headers"])


@then("a exclusão é concluída com código 204")
def then_delete_ok(delete_response) -> None:
    assert delete_response.status_code == 204
