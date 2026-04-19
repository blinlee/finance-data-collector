from finance_data_collector import __all__
from finance_data_collector.cli import app


def test_package_imports():
    assert isinstance(__all__, list)


def test_cli_app_imports():
    assert app is not None
