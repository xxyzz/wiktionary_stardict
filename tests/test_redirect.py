import sqlite3
from contextlib import closing
from unittest import TestCase

from wiktionary_stardict.db import init_db, insert_data, iter_forms, update_index_num
from wiktionary_stardict.redirect import add_redirects


class RedirectTest(TestCase):
    maxDiff = None

    def setUp(self):
        import random
        import string
        from pathlib import Path

        db_name = "".join(random.choices(string.ascii_letters, k=20))
        self.rdb_path = Path(f"build/{db_name}_redirect.db")
        with closing(sqlite3.connect(self.rdb_path)) as conn:
            conn.execute("""
            CREATE TABLE redirect (
              from_id  INTEGER,
              title    TEXT,
              fragment TEXT,
              PRIMARY KEY (from_id, title))""")
            conn.commit()
        self.db_path = Path(f"build/{db_name}.db")
        self.conn = init_db(db_name)

    def tearDown(self):
        self.conn.close()
        self.db_path.unlink()
        self.rdb_path.unlink()

    def test_add_redirect(self):
        with closing(sqlite3.connect(self.rdb_path)) as r_conn:
            r_conn.executemany(
                "INSERT INTO redirect VALUES(?, ?, ?)",
                [
                    (0, "get that bag", "English:_money"),
                    (0, "get the bag", "English:_money"),
                    (0, "no match id", "id"),
                    (0, "no id", ""),
                ],
            )
            r_conn.commit()
        insert_data(
            self.conn,
            "bag",
            0,
            "bag noun",
            ["bag"],
            ids=["English", "Noun", "English:_money"],
        )
        insert_data(self.conn, "bag", 0, "bag verb", ["bag"], ids=["English", "Verb"])
        update_index_num(self.conn)
        add_redirects(self.conn, self.rdb_path)
        self.assertEqual(
            list(iter_forms(self.conn)),
            [
                ("get that bag", 0),
                ("get the bag", 0),
                ("no id", 0),
                ("no id", 1),
                ("no match id", 0),
                ("no match id", 1),
            ],
        )

    def test_dont_add_duplicated_form(self):
        with closing(sqlite3.connect(self.rdb_path)) as r_conn:
            r_conn.executemany(
                "INSERT INTO redirect VALUES(?, ?, ?)",
                [(0, "＃MeToo", "")],
            )
            r_conn.commit()
        insert_data(
            self.conn, "Unsupported titles/`num`MeToo", 0, "＃MeToo def", ["＃MeToo"]
        )
        update_index_num(self.conn)
        add_redirects(self.conn, self.rdb_path)
        self.assertEqual(list(iter_forms(self.conn)), [])
