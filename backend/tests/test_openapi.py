"""Ensure every MVP API route is registered in OpenAPI."""

from httpx import AsyncClient

EXPECTED_PATHS = {
    "/health",
    "/health/ready",
    "/api/sources",
    "/api/posts",
    "/api/collection/run",
    "/api/signals",
}


async def test_openapi_includes_all_mvp_paths(client: AsyncClient) -> None:
    response = await client.get("/openapi.json")
    assert response.status_code == 200

    paths = set(response.json()["paths"])
    assert EXPECTED_PATHS.issubset(paths)


async def test_openapi_stock_detail_path_is_parameterized(client: AsyncClient) -> None:
    response = await client.get("/openapi.json")
    paths = response.json()["paths"]

    assert "/api/stocks/{ticker}" in paths
    assert "/api/posts/{post_id}" in paths
