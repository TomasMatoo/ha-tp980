import pytest


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture(autouse=True)
def mock_bluetooth(enable_bluetooth):
    """Mock the Bluetooth stack."""
