import uuid
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from src.services.task_service import TaskService
from src.shared.types import TaskStatus


class TestTaskService:
    @pytest.fixture
    def db_session(self):
        return AsyncMock()

    @pytest.fixture
    def service(self, db_session):
        return TaskService(db_session)

    async def test_create_task(self, service, db_session):
        async def _mock_refresh(instance):
            instance.status = TaskStatus.PENDING

        with patch.object(db_session, "add"), \
             patch.object(db_session, "commit", new_callable=AsyncMock), \
             patch.object(db_session, "refresh", side_effect=_mock_refresh):
            task = await service.create_task("test prompt", max_iterations=30)
            assert task.prompt == "test prompt"
            assert task.status == TaskStatus.PENDING
            assert task.max_iterations == 30

    async def test_get_task_not_found(self, service, db_session):
        db_session.get = AsyncMock(return_value=None)
        with pytest.raises(Exception):
            await service.get_task(uuid.uuid4())

    async def test_cancel_task(self, service, db_session):
        mock_task = MagicMock()
        mock_task.status = TaskStatus.RUNNING
        db_session.get = AsyncMock(return_value=mock_task)
        with patch.object(db_session, "commit", new_callable=AsyncMock):
            result = await service.cancel_task(uuid.uuid4())
            assert result.status == TaskStatus.CANCELLED
