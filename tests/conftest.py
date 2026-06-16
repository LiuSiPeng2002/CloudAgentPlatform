import os

# Ensure DEEPSEEK_API_KEY is set before any test imports from src.shared.config,
# so the module-level `settings = Settings()` doesn't fail during collection.
os.environ.setdefault("DEEPSEEK_API_KEY", "test-key-for-test-collection")
