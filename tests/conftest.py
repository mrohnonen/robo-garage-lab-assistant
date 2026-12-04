import pytest

from app import create_app


@pytest.fixture
def app(tmp_path):
    app = create_app(llm=None, instance_path=str(tmp_path))
    app.config.update(TESTING=True)
    return app


@pytest.fixture
def client(app):
    return app.test_client()
