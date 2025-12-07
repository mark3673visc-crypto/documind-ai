import pytest

from app.services import providers
from app.services.providers import ProviderError, _retry_after_seconds, with_retries


@pytest.fixture
def sleeps(monkeypatch):
    calls: list[float] = []
    monkeypatch.setattr(providers.time, "sleep", calls.append)
    return calls


def _flaky(errors: list[ProviderError]):
    def fn():
        if errors:
            raise errors.pop(0)
        return "ok"

    return fn


def _quota(retry_after: float | None = 20) -> ProviderError:
    return ProviderError("rate limited", transient=True, quota=True, retry_after=retry_after)


def test_background_work_waits_out_rate_limits(sleeps):
    fn = _flaky([_quota(20), _quota(None), _quota(500)])
    assert with_retries(fn, quota_attempts=8) == "ok"
    # Uses the provider's delay, defaults to 30s, and caps very long waits.
    assert sleeps == [21.0, 31.0, 66.0]


def test_interactive_calls_fail_fast_on_rate_limits(sleeps):
    fn = _flaky([_quota(), _quota(), _quota()])
    with pytest.raises(ProviderError):
        with_retries(fn, attempts=2)
    assert sleeps == [1.5]


def test_non_transient_errors_are_not_retried(sleeps):
    with pytest.raises(ProviderError):
        with_retries(_flaky([ProviderError("bad request")]), quota_attempts=8)
    assert sleeps == []


def test_retry_after_is_parsed_from_provider_error_text():
    assert _retry_after_seconds("... 'retryDelay': '21s'}]}") == 21.0
    assert _retry_after_seconds("no hint here") is None
