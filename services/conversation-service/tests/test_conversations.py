from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.api.dependencies import get_conversation_service


class FakeConversationService:
    async def create_conversation(self, data):
        return SimpleNamespace(
            id=uuid4(),
            customer_id=data.customer_id,
            operator_id=data.operator_id,
            status="active",
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )


@pytest.fixture
def fake_conversation_service(app):
    service = FakeConversationService()

    app.dependency_overrides[get_conversation_service] = lambda: service

    return service


@pytest.mark.asyncio
async def test_create_conversation(client, fake_conversation_service):
    customer_id = uuid4()

    response = await client.post(
        "/conversations/",
        json={
            "customer_id": str(customer_id),
        },
    )

    assert response.status_code == 201

    body = response.json()

    assert body["customer_id"] == str(customer_id)
    assert body["status"] == "active"
    assert "id" in body
    assert "created_at" in body


@pytest.mark.asyncio
async def test_create_conversation_invalid_customer_id(client):
    customer_id = "not-a-uuid"

    response = await client.post(
        "/conversations/",
        json={
            "customer_id": str(customer_id),
        },
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_conversation_missing_customer_id(client):
    response = await client.post(
        "/conversations/",
        json={},
    )

    assert response.status_code == 422

import pytest
from unittest.mock import AsyncMock, MagicMock
from types import SimpleNamespace
from fastapi import HTTPException

from app.services.message import MessageService

@pytest.mark.asyncio
async def test_create_message_closed_conversation():
    session = MagicMock()
    session.begin.return_value.__aenter__ = AsyncMock()
    session.begin.return_value.__aexit__ = AsyncMock(return_value=False)

    conversation_repository = MagicMock()
    conversation_repository.get_by_id = AsyncMock(
        return_value=SimpleNamespace(status="closed")
    )

    message_repository = MagicMock()
    message_repository.create_message = AsyncMock()

    service = MessageService(
        session=session,
        message_repository=message_repository,
        conversation_repository=conversation_repository,
    )

    with pytest.raises(HTTPException) as exc:
        await service.create_message()

    assert exc.value.status_code == 409
    message_repository.create_message.assert_not_awaited()