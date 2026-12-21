import json
import math
from http.client import HTTPConnection

MODEL = "bge-m3:latest"


def request(endpoint, **payload):
    client = HTTPConnection("127.0.0.1", 11434, timeout=180)
    try:
        body = json.dumps(payload) if payload else None
        client.request(
            "POST" if body else "GET",
            f"/api/{endpoint}",
            body,
            {"Content-Type": "application/json"},
        )
        response = client.getresponse()
        if response.status != 200:
            raise RuntimeError(f"Ollama {endpoint} failed ({response.status})")
        return json.load(response)
    finally:
        client.close()


def model_digest() -> str:
    for model in request("tags")["models"]:
        if model["name"] == MODEL and model["digest"]:
            return model["digest"]
    raise RuntimeError("BGE-M3 is missing")


def embed(texts: list[str]) -> list[list[float]]:
    vectors = request("embed", model=MODEL, input=texts, truncate=False)["embeddings"]
    if not isinstance(vectors, list) or len(vectors) != len(texts):
        raise ValueError("Unexpected embedding count")
    for vector in vectors:
        if (
            not isinstance(vector, list)
            or len(vector) != 1024
            or not all(type(x) in (int, float) and math.isfinite(x) for x in vector)
            or not any(vector)
        ):
            raise ValueError("Invalid BGE-M3 vector")
    return vectors
