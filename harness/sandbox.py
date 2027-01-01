import sqlite3
import time


class Sandbox:
    """A fresh in-memory database for every run."""

    def __init__(self, setup_sql):
        self.db = sqlite3.connect(":memory:", isolation_level=None)
        self.db.executescript(setup_sql)
        # The agent must not reach files on disk through ATTACH.
        self.db.set_authorizer(self._default_rules)

    @staticmethod
    def _default_rules(action, *_):
        return sqlite3.SQLITE_DENY if action == sqlite3.SQLITE_ATTACH else sqlite3.SQLITE_OK

    def run_sql(self, query, rules=None):
        deadline = time.monotonic() + 2  # stop runaway queries
        self.db.set_progress_handler(lambda: time.monotonic() > deadline, 1000)
        try:
            if rules:
                self.db.set_authorizer(rules)
            rows = self.db.execute(query).fetchmany(50)
            return {"ok": True, "rows": rows}
        except (sqlite3.Error, sqlite3.Warning) as e:
            return {"ok": False, "error": str(e)}
        finally:
            self.db.set_progress_handler(None, 0)
            self.db.set_authorizer(self._default_rules)

    def snapshot(self):
        """Every table's definition and rows, for comparing states."""
        tables = self.db.execute(
            "SELECT name, sql FROM sqlite_master ORDER BY name").fetchall()
        return {
            name: (sql, sorted(map(repr, self.db.execute(f'SELECT * FROM "{name}"'))))
            if sql and sql.upper().startswith("CREATE TABLE") else (sql, [])
            for name, sql in tables
        }
