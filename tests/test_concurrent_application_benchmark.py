from benchmarks import concurrent_application_benchmark as benchmark


def test_percentile_uses_nearest_rank():
    assert benchmark.percentile([1, 2, 3, 4, 5], 0.95) == 5


def test_percentile_handles_empty_values():
    assert benchmark.percentile([], 0.95) == 0.0


def test_run_operation_checks_permission_convergence():
    class FakeApplication:
        def set_desired_permissions(self, username, permissions):
            self.desired = list(permissions)

        def reconcile(self, username):
            self.effective = list(self.desired)

        def show_permissions(self, username):
            return {"desired": self.desired, "effective": self.effective}

    benchmark.run_operation(FakeApplication(), "principal")


def test_run_operation_raises_on_permission_divergence():
    class DivergentApplication:
        def set_desired_permissions(self, username, permissions):
            pass

        def reconcile(self, username):
            pass

        def show_permissions(self, username):
            return {"desired": ["a"], "effective": ["b"]}

    import pytest
    with pytest.raises(AssertionError, match="diverged"):
        benchmark.run_operation(DivergentApplication(), "principal")


def test_cleanup_deletes_only_the_exact_prefix():
    calls = {}

    class Cursor:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def execute(self, query, parameters):
            calls["query"] = query
            calls["parameters"] = parameters

    class Connection:
        def cursor(self):
            return Cursor()

        def commit(self):
            calls["committed"] = True

        def rollback(self):
            calls["rolled_back"] = True

        def close(self):
            calls["closed"] = True

    benchmark.cleanup_principals("native", "cb_unique_token", connector=lambda implementation: Connection())
    assert "LEFT(username, CHAR_LENGTH(%s)) = %s" in calls["query"]
    assert calls["parameters"] == ("cb_unique_token", "cb_unique_token")
    assert calls["committed"] and calls["closed"]
