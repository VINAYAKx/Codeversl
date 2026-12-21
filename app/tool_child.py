"""POSIX limits set before starting a reviewed tool. This is NOT a general jail."""

import sys, resource, os, sqlite3, json


def cap(which, n):
    hard = resource.getrlimit(which)[1]
    resource.setrlimit(
        which, (n if hard == resource.RLIM_INFINITY else min(hard, n),) * 2
    )


def query():
    db = sqlite3.connect(":memory:")
    db.enable_load_extension(False) if hasattr(db, "enable_load_extension") else None
    db.execute("PRAGMA temp_store=MEMORY")
    db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 65536)
    db.setlimit(sqlite3.SQLITE_LIMIT_COLUMN, 100)
    db.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED, 0)
    db.setlimit(sqlite3.SQLITE_LIMIT_EXPR_DEPTH, 80)
    db.setlimit(sqlite3.SQLITE_LIMIT_VDBE_OP, 25000)
    safe = {
        sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_READ,
        sqlite3.SQLITE_RECURSIVE,
        sqlite3.SQLITE_FUNCTION,
    }

    def guard(action, p1, p2, db_name, trigger):
        if action not in safe or (
            action == sqlite3.SQLITE_FUNCTION
            and (p2 or "").lower() in {"load_extension", "readfile", "writefile"}
        ):
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    db.set_authorizer(guard)
    budget = iter(range(2000))
    db.set_progress_handler(lambda: next(budget, None) is None, 1000)
    try:
        for row in db.execute(sys.stdin.read()):
            print("|".join(str(v) for v in row))
    except sqlite3.Error as exc:
        sys.exit(65 if "authoriz" in str(exc) or "prohibited" in str(exc) else 69)
    finally:
        db.close()


if __name__ == "__main__":
    build = sys.argv[1] == "build"
    cap(resource.RLIMIT_CORE, 0)
    cap(resource.RLIMIT_CPU, 14 if build else 3)
    cap(resource.RLIMIT_NOFILE, 128)
    cap(resource.RLIMIT_FSIZE, 32 * 1024**2 if build else 65536)
    if sys.platform == "linux":
        cap(
            resource.RLIMIT_AS,
            (4096 if build or sys.argv[1] == "node" else 512) * 1024**2,
        )
    if sys.argv[1] == "sql":
        query()
    else:
        os.execv(sys.argv[2], sys.argv[2:])
