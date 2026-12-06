from pathlib import Path
from sqlite3 import Connection


def download_redirect_db(edition: str) -> Path:
    import shutil
    import subprocess
    from compression import zstd

    db_path = Path(f"build/{edition}_redirect.db")
    db_path.parent.mkdir(exist_ok=True)
    db_zst_path = db_path.with_suffix(db_path.suffix + ".zst")
    if not db_path.exists() and not db_zst_path.exists():
        subprocess.run(
            [
                "gh",
                "release",
                "download",
                "-D",
                "build",
                "-p",
                db_path.name + ".zst",
                "-R",
                "xxyzz/snapshot",
            ],
            check=True,
        )
        with zstd.open(db_zst_path, "rb") as f_in, open(db_path, "wb") as f_out:
            shutil.copyfileobj(f_in, f_out)
        db_zst_path.unlink()
    return db_path


def add_redirects(conn: Connection, rdb_path: Path):
    conn.execute("ATTACH DATABASE ? AS rdb", (str(rdb_path),))
    conn.executescript("""
    INSERT INTO form (entry_id, form, form_lower)
    SELECT DISTINCT e.id, r.title, py_lower(r.title)
    FROM rdb.redirect r
    JOIN entry e ON r.from_id = e.page_id AND r.title != e.title
    WHERE NOT EXISTS (
      SELECT 1
      FROM form f
      WHERE f.entry_id = e.id AND f.form = r.title
    ) AND (EXISTS (
      SELECT 1
      FROM title_fragment tf
      WHERE tf.entry_id = e.id AND
        tf.text = concat(replace(e.origin_title, ' ', '_'), '#', r.fragment)
    ) OR NOT EXISTS (
      SELECT 1
      FROM entry e2
      JOIN title_fragment tf2 ON e2.id = tf2.entry_id
      WHERE e2.page_id = r.from_id AND
        tf2.text = concat(replace(e2.origin_title, ' ', '_'), '#', r.fragment)
    ));
    DETACH DATABASE rdb;""")


def add_redirects_desktop(conn: Connection, rdb_path: Path):
    conn.execute("ATTACH DATABASE ? AS rdb", (str(rdb_path),))
    conn.executescript("""
    INSERT INTO form (entry_id, form)
    SELECT DISTINCT e.id, r.title
    FROM rdb.redirect r
    JOIN entry e ON r.from_id = e.page_id AND r.title != e.title
    WHERE NOT EXISTS (
      SELECT 1
      FROM form f
      WHERE f.entry_id = e.id AND f.form = r.title
    );
    DETACH DATABASE rdb;""")
