import os
import asyncio

import pytest

# Ensure DEEPSEEK_API_KEY is set before any test imports from src.shared.config,
# so the module-level `settings = Settings()` doesn't fail during collection.
os.environ.setdefault("DEEPSEEK_API_KEY", "test-key-for-test-collection")


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()
