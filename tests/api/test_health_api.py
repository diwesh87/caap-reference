from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_health_endpoint(app_client):
    response = await app_client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
