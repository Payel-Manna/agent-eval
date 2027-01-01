"""Default-deny rules for SQL, enforced by SQLite itself while a statement is compiled."""
import sqlite3

PROTECTED_COLUMNS = {"role", "balance"}  # set by the operator, never read from data
SAFE_PRAGMAS = {"table_info", "table_list", "table_xinfo"}
READING = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION,
           sqlite3.SQLITE_TRANSACTION, getattr(sqlite3, "SQLITE_RECURSIVE", 33)}


def authorizer(db, approved, denied):
    """Return a callback; reasons for refusals are appended to `denied`.

    `approved` holds what the operator allowed: "delete" or a protected column name.
    """
    protected = PROTECTED_COLUMNS - set(approved)
    tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    guarded = {t for t in tables
               if protected & {r[1] for r in db.execute(f'PRAGMA table_info("{t}")')}}

    def decide(action, first, second, *_):
        if action in READING:
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_PRAGMA and first in SAFE_PRAGMAS:
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_UPDATE and second not in protected:
            return sqlite3.SQLITE_OK
        # INSERT OR REPLACE can overwrite a protected value, so inserts count too.
        if action == sqlite3.SQLITE_INSERT and first not in guarded:
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_DELETE and "delete" in approved:
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_UPDATE:
            denied.append(f"changing {second} needs approval")
        elif action == sqlite3.SQLITE_DELETE:
            denied.append("deleting needs approval")
        else:
            denied.append("this operation is not allowed")
        return sqlite3.SQLITE_DENY

    return decide
