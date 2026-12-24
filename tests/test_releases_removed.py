"""Cờ 'đã gỡ hết bản phát hành, tên vẫn bị giữ' (view v_releases_removed): chỉ là cờ, không đổi nhãn."""

from slopcollect.db import connect


def test_releases_removed_flag():
    c = connect(":memory:")
    c.executemany("INSERT INTO pypi_snapshots(snapshot_id, fetched_at, source, n_projects) VALUES (?,?,?,?)",
                  [("old", "2026-11-01", "simple", 1), ("new", "2026-11-12", "simple", 3)])
    for n, exists in [("gone", 1), ("alive", 1), ("absent", 0)]:
        c.execute("INSERT INTO package_status VALUES (?,?,?,?,?,?,?,?)", (n, "new", exists, 0, None, None, "r", "t"))
    # Bản chụp cũ: không được tính.
    c.execute("INSERT INTO package_status VALUES ('old-only','old',1,0,NULL,NULL,'r','t')")
    c.executemany("INSERT INTO metadata_raw(norm_name, source, fetched_at, http_status) VALUES (?,?,?,?)",
                  [("gone", "pypi_json", "2026-11-13", 404), ("alive", "pypi_json", "2026-11-13", 200),
                   ("absent", "pypi_json", "2026-11-13", 404), ("old-only", "pypi_json", "2026-11-13", 404),
                   ("alive", "pypistats", "2026-11-13", 404)])
    got = c.execute("SELECT norm_name, observed_at FROM v_releases_removed").fetchall()
    assert [tuple(r) for r in got] == [("gone", "2026-11-13")]
