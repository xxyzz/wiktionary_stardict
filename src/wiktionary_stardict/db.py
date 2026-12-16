from collections.abc import Iterator, Sequence
from pathlib import Path
from sqlite3 import Connection


def init_db(lemma_lang: str) -> Connection:
    import sqlite3

    db_path = Path(f"build/{lemma_lang}.db")
    if db_path.exists():
        db_path.unlink()
    db_path.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.executescript("""
    PRAGMA foreign_keys = ON;
    PRAGMA journal_mode = WAL;
    PRAGMA synchronous = NORMAL;
    CREATE TABLE entry (
      id           INTEGER PRIMARY KEY,
      title        TEXT,
      title_lower  TEXT,
      definition   TEXT,
      form_of_only INTEGER,
      index_num    INTEGER,
      origin_title TEXT,
      page_id      INTEGER
    );

    CREATE TABLE form (
      id         INTEGER PRIMARY KEY,
      entry_id   INTEGER,
      form       TEXT,
      form_lower TEXT,
      FOREIGN KEY(entry_id) REFERENCES entry(id)
    );

    -- generated forms, only exported if nothing else has the same spelling
    CREATE TABLE extra_form (
      id         INTEGER PRIMARY KEY,
      entry_id   INTEGER,
      form       TEXT,
      form_lower TEXT,
      FOREIGN KEY(entry_id) REFERENCES entry(id)
    );

    CREATE TABLE form_of (
      id       INTEGER PRIMARY KEY,
      entry_id INTEGER,
      target   TEXT,
      FOREIGN KEY(entry_id) REFERENCES entry(id)
    );

    CREATE TABLE image (
      id  INTEGER PRIMARY KEY,
      entry_id INTEGER,
      url TEXT,
      FOREIGN KEY(entry_id) REFERENCES entry(id)
    );

    CREATE TABLE title_fragment (
      id       INTEGER PRIMARY KEY,
      entry_id INTEGER,
      text     TEXT,
      FOREIGN KEY(entry_id) REFERENCES entry(id)
    );

    CREATE TABLE link (
      id       INTEGER PRIMARY KEY,
      entry_id INTEGER,
      href     TEXT,
      FOREIGN KEY(entry_id) REFERENCES entry(id)
    );
    """)
    create_sql_function(conn)
    return conn


def create_sql_function(conn: Connection):
    conn.create_function("py_lower", 1, str.lower, deterministic=True)


def create_indexes(conn: Connection):
    conn.executescript("""
    CREATE INDEX entry_index ON entry (origin_title);
    CREATE INDEX entry_page_id_index ON entry (page_id);
    CREATE INDEX form_index ON form (entry_id, form);
    CREATE INDEX form_of_index ON form_of (entry_id);
    CREATE INDEX image_index ON image (entry_id);
    CREATE INDEX fragment_index ON title_fragment (text, entry_id);
    CREATE INDEX link_index ON link (href, entry_id);
    PRAGMA optimize;""")


def update_index_num(conn: Connection):
    conn.execute("""
    WITH rn AS (
      SELECT e.id, row_number() OVER (ORDER BY e.title_lower, e.title) - 1 AS index_num
      FROM entry e
      WHERE e.form_of_only = 0 OR (e.form_of_only = 1 AND (
      NOT EXISTS (
        SELECT 1 FROM form_of fo
        JOIN entry e2 ON fo.target = e2.origin_title
        WHERE fo.entry_id = e.id
        UNION ALL
        SELECT 1 FROM form_of fo
        JOIN title_fragment tf ON fo.target = tf.text
        JOIN entry e2 ON e2.id = tf.entry_id
        WHERE fo.entry_id = e.id
    ))))
    UPDATE entry AS e
    SET index_num = rn.index_num
    FROM rn
    WHERE e.id = rn.id""")


def check_def_len(conn: Connection) -> bool:
    for (use_64_bits,) in conn.execute("""
    SELECT sum(octet_length(e.definition)) > 0xFFFFFFFF
    FROM entry e WHERE e.index_num IS NOT NULL"""):
        return bool(use_64_bits)
    return False


def iter_entries(conn: Connection):
    for definition, title, images in conn.execute("""
        SELECT e.definition, e.title, group_concat(i.url, '<sep>')
        FROM entry e
        LEFT JOIN image i ON i.entry_id = e.id
        WHERE e.index_num IS NOT NULL
        GROUP BY e.id ORDER BY e.title_lower, e.title"""):
        yield (definition, title, images.split("<sep>") if images is not None else [])


def iter_forms(conn: Connection):
    yield from conn.execute("""
    WITH RECURSIVE walk(title, title_lower, form, form_lower, e_id, index_num) AS(
      SELECT title, title_lower, form, form_lower, e.id, index_num
      FROM entry e
      LEFT JOIN form f ON f.entry_id = e.id
      WHERE e.index_num IS NULL

      UNION

      SELECT w.title, w.title_lower, w.form, w.form_lower, te.id, te.index_num
      FROM walk w
      JOIN form_of fo ON fo.entry_id = w.e_id
      JOIN entry te ON te.origin_title = fo.target
      WHERE w.index_num IS NULL AND (w.form IS NULL OR w.form != te.title)
        AND (
          NOT EXISTS (
            SELECT 1 FROM entry t_e JOIN form t_f ON t_f.entry_id = t_e.id
            WHERE t_e.origin_title = fo.target AND t_f.form = w.title
          )
          OR EXISTS (
            SELECT 1 FROM form t_f WHERE t_f.entry_id = te.id AND t_f.form = w.title
          )
        )
        AND NOT (
          te.index_num IS NULL AND EXISTS (
            SELECT 1 FROM form f WHERE f.entry_id = te.id AND f.form = w.title
          ) AND NOT EXISTS (
            SELECT 1 FROM form f WHERE f.entry_id = w.e_id AND NOT EXISTS (
              SELECT 1 FROM form t_f WHERE t_f.entry_id = te.id AND t_f.form = f.form
            )
          )
        )

      UNION

      SELECT w.title, w.title_lower, w.form, w.form_lower, te.id, te.index_num
      FROM walk w
      JOIN form_of fo ON fo.entry_id = w.e_id
      JOIN title_fragment tf ON tf.text = fo.target
      JOIN entry te ON te.id = tf.entry_id
      WHERE w.index_num IS NULL AND (w.form IS NULL OR w.form != te.title)
        AND (
          NOT EXISTS (
            SELECT 1 FROM entry t_e
            JOIN form t_f ON t_f.entry_id = t_e.id
            JOIN title_fragment t_tf ON t_tf.entry_id = t_e.id
            WHERE t_tf.text = fo.target AND t_f.form = w.title
          )
          OR EXISTS (
            SELECT 1 FROM form t_f WHERE t_f.entry_id = te.id AND t_f.form = w.title
          )
        )
        AND NOT (
          te.index_num IS NULL AND EXISTS (
            SELECT 1 FROM form f WHERE f.entry_id = te.id AND f.form = w.title
          ) AND NOT EXISTS (
            SELECT 1 FROM form f WHERE f.entry_id = w.e_id AND NOT EXISTS (
              SELECT 1 FROM form t_f WHERE t_f.entry_id = te.id AND t_f.form = f.form
            )
          )
        )
    )
    , source_form AS MATERIALIZED (
      SELECT f.form_lower, f.form, e.index_num
      FROM form f
      JOIN entry e ON f.entry_id = e.id
      WHERE e.index_num IS NOT NULL
      UNION ALL
      SELECT title_lower AS form_lower, title AS form, index_num
      FROM walk WHERE index_num IS NOT NULL
      UNION ALL
      SELECT form_lower, form, index_num
      FROM walk
      WHERE index_num IS NOT NULL AND form IS NOT NULL
    )
    SELECT DISTINCT form, index_num FROM (
      SELECT form_lower, form, index_num FROM source_form
      UNION ALL
      SELECT x.form_lower, x.form, e.index_num
      FROM extra_form x
      JOIN entry e ON x.entry_id = e.id
      WHERE e.index_num IS NOT NULL
        AND x.form_lower NOT IN (SELECT form_lower FROM source_form)
        AND x.form_lower NOT IN (
          SELECT title_lower FROM entry WHERE index_num IS NOT NULL
        )
    )
    ORDER BY form_lower, form
    """)


FORMS_LIMIT = 100


def delete_problematic_forms(conn: Connection):
    # some unexpected forms like pronoun link to too many entries,
    # keep 100 and delete the rest
    conn.execute(
        """
    WITH bad_form AS (
      SELECT form
      FROM form
      GROUP BY form
      HAVING COUNT(DISTINCT entry_id) > :limit
    ),
    delete_id AS (
      SELECT f.id, row_number() OVER (PARTITION BY f.form ORDER BY f.id) AS rn
      FROM form AS f
      JOIN bad_form AS b ON f.form = b.form
    )
    DELETE FROM form
    WHERE id IN (
     SELECT id
     FROM delete_id
     WHERE rn > :limit
    )
    """,
        {"limit": FORMS_LIMIT},
    )


def insert_data(
    conn: Connection,
    page_name: str,
    page_id: int,
    definition: str,
    forms: list[str],
    form_of_only: bool = False,
    form_of_targets: Sequence[str] = (),
    images: Sequence[str] = (),
    ids: Sequence[str] = (),
    links: Sequence[str] = (),
    extra_forms: Sequence[str] = (),
):
    for (entry_id,) in conn.execute(
        """
        INSERT INTO entry
        (title, title_lower, page_id, definition, form_of_only, origin_title)
        VALUES(?, ?, ?, ?, ?, ?) RETURNING id
        """,
        (forms[0], forms[0].lower(), page_id, definition, form_of_only, page_name),
    ):
        conn.executemany(
            "INSERT INTO form (entry_id, form, form_lower) VALUES(?, ?, ?)",
            ((entry_id, form, form.lower()) for form in forms[1:]),
        )
        conn.executemany(
            "INSERT INTO form_of (entry_id, target) VALUES(?, ?)",
            ((entry_id, target) for target in form_of_targets),
        )
        conn.executemany(
            "INSERT INTO image (entry_id, url) VALUES(?, ?)",
            ((entry_id, url) for url in images),
        )
        conn.executemany(
            "INSERT INTO title_fragment (entry_id, text) VALUES(?, ?)",
            ((entry_id, f"{page_name.replace(' ', '_')}#{id}") for id in ids),
        )
        conn.executemany(
            "INSERT INTO link (entry_id, href) VALUES(?, ?)",
            ((entry_id, href) for href in links),
        )
        conn.executemany(
            "INSERT INTO extra_form (entry_id, form, form_lower) VALUES(?, ?, ?)",
            ((entry_id, form, form.lower()) for form in extra_forms),
        )


def insert_fragment_forms(conn: Connection):
    conn.execute("""
    INSERT INTO form (entry_id, form, form_lower)
    SELECT DISTINCT tf.entry_id, text, py_lower(text)
    FROM title_fragment tf
    JOIN link l ON l.href = tf.text
    JOIN entry e ON e.id = tf.entry_id
    WHERE e.index_num IS NOT NULL""")


def delete_links(conn: Connection):
    conn.execute("""
    DELETE FROM link
    WHERE EXISTS (
      SELECT 1
      FROM entry e
      WHERE e.id = link.entry_id AND e.index_num IS NULL
    ) OR (
      NOT EXISTS (
        SELECT 1
        FROM title_fragment tf
        JOIN entry e ON e.id = tf.entry_id
        WHERE tf.text = link.href AND e.index_num IS NOT NULL
    ) OR (
      SELECT count(DISTINCT tf.entry_id)
      FROM title_fragment tf
      JOIN entry e ON e.id = tf.entry_id
      WHERE tf.text = link.href AND e.index_num IS NOT NULL
    ) = (
      SELECT count(DISTINCT e.id)
      FROM entry e
      WHERE e.origin_title =
        replace(substr(link.href, 0, instr(link.href, '#')), '_', ' ') AND
        e.index_num IS NOT NULL
    ))""")


def iter_entry_with_links(conn: Connection):
    for id, definition, links in conn.execute("""
    SELECT e.id, e.definition, group_concat(l.href, '<sep>')
    FROM entry e
    LEFT JOIN link l ON e.id = l.entry_id
    WHERE e.index_num IS NOT NULL
    GROUP BY e.id, e.definition"""):
        yield id, definition, [] if links is None else links.split("<sep>")


def update_entry_links(conn: Connection, data: Iterator[tuple[str, int]]):
    conn.executemany("UPDATE entry SET definition = ? WHERE id = ?", data)


def insert_data_desktop(
    conn: Connection,
    page_name: str,
    page_id: int,
    definition: str,
    forms: list[str],
    form_of_only: bool = False,
    form_of_targets: Sequence[str] = (),
    images: Sequence[str] = (),
):
    for (entry_id,) in conn.execute(
        """
        INSERT INTO entry
        (title, page_id, definition, form_of_only, origin_title)
        VALUES(?, ?, ?, ?, ?) RETURNING id
        """,
        (forms[0], page_id, definition, form_of_only, page_name),
    ):
        conn.executemany(
            "INSERT INTO form (entry_id, form) VALUES(?, ?)",
            ((entry_id, form) for form in forms[1:]),
        )
        conn.executemany(
            "INSERT INTO form_of (entry_id, target) VALUES(?, ?)",
            ((entry_id, target) for target in form_of_targets),
        )
        conn.executemany(
            "INSERT INTO image (entry_id, url) VALUES(?, ?)",
            ((entry_id, url) for url in images),
        )


def update_index_num_desktop(conn: Connection):
    conn.execute("""
    UPDATE entry AS e
    SET index_num = 0
    WHERE e.form_of_only = 0 OR (e.form_of_only = 1 AND (
      NOT EXISTS (
        SELECT 1 FROM form_of fo
        JOIN entry e2 ON fo.target = e2.origin_title
        WHERE fo.entry_id = e.id
    )))""")


def iter_entries_desktop(conn: Connection):
    for id, definition, title, images in conn.execute("""
        SELECT e.id, e.definition, e.title, group_concat(i.url, '<sep>')
        FROM entry e
        LEFT JOIN image i ON i.entry_id = e.id
        WHERE e.index_num IS NOT NULL
        GROUP BY e.id"""):
        yield (
            id,
            definition,
            title,
            images.split("<sep>") if images is not None else [],
        )


def iter_forms_desktop(conn: Connection):
    yield from conn.execute("""
    WITH RECURSIVE walk(title, form, id, index_num) AS(
      SELECT title, form, e.id, index_num
      FROM entry e
      LEFT JOIN form f ON f.entry_id = e.id
      WHERE e.index_num IS NULL

      UNION

      SELECT w.title, w.form, te.id, te.index_num
      FROM walk w
      JOIN form_of fo ON fo.entry_id = w.id
      JOIN entry te ON te.origin_title = fo.target
      WHERE w.index_num IS NULL AND (w.form IS NULL OR w.form != te.title)
        AND (
          NOT EXISTS (
            SELECT 1 FROM entry t_e JOIN form t_f ON t_f.entry_id = t_e.id
            WHERE t_e.origin_title = fo.target AND t_f.form = w.title
          )
          OR EXISTS (
            SELECT 1 FROM form t_f WHERE t_f.entry_id = te.id AND t_f.form = w.title
          )
        )
        AND NOT (
          te.index_num IS NULL AND EXISTS (
            SELECT 1 FROM form f WHERE f.entry_id = te.id AND f.form = w.title
          ) AND NOT EXISTS (
            SELECT 1 FROM form f WHERE f.entry_id = w.id AND NOT EXISTS (
              SELECT 1 FROM form t_f WHERE t_f.entry_id = te.id AND t_f.form = f.form
            )
          )
        )
    )
    SELECT DISTINCT form, id FROM (
      SELECT f.form, e.id
      FROM form f
      JOIN entry e ON f.entry_id = e.id
      WHERE e.index_num IS NOT NULL
      UNION ALL
      SELECT title AS form, id
      FROM walk WHERE index_num IS NOT NULL
      UNION ALL
      SELECT form, id
      FROM walk
      WHERE index_num IS NOT NULL AND form IS NOT NULL
    )
    """)
