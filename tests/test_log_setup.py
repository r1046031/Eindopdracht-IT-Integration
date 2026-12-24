import logging

import pytest

from src.shared.log_setup import NOISY_LOGGERS, configure_logging


@pytest.fixture(autouse=True)
def restore_log_levels():
    loggers = [logging.getLogger(name) for name in NOISY_LOGGERS]
    levels = [logger.level for logger in loggers]
    yield
    for logger, level in zip(loggers, levels):
        logger.setLevel(level)


@pytest.mark.parametrize(
    "name", ["httpx", "azure.core.pipeline.policies.http_logging_policy", "azure.servicebus"]
)
def test_request_logs_of_libraries_are_hidden(name):
    configure_logging()

    assert not logging.getLogger(name).isEnabledFor(logging.INFO)
    assert logging.getLogger(name).isEnabledFor(logging.WARNING)
