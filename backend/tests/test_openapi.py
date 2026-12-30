from fastapi.testclient import TestClient

from backend.main import app

schema = TestClient(app).get("/openapi.json").json()
operations = [
    operation for path in schema["paths"].values() for operation in path.values()
]


def body_schema(operation):
    reference = operation["requestBody"]["content"]["application/json"]["schema"]
    return schema["components"]["schemas"][reference["$ref"].split("/")[-1]]


def test_every_operation_has_an_id_and_a_one_line_docstring():
    for operation in operations:
        assert operation["operationId"]
        assert operation["description"]
        assert "\n" not in operation["description"]


def test_no_operation_has_optional_inputs():
    for operation in operations:
        for parameter in operation.get("parameters", []):
            assert parameter["required"], operation["operationId"]
        if "requestBody" in operation:
            assert operation["requestBody"]["required"], operation["operationId"]
            body = body_schema(operation)
            assert set(body["properties"]) == set(body["required"])
