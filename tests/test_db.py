from collections import defaultdict
from pathlib import Path
from unittest import TestCase

from wiktionary_stardict.db import (
    FORMS_LIMIT,
    create_indexes,
    delete_links,
    delete_problematic_forms,
    init_db,
    insert_data,
    insert_fragment_forms,
    iter_entries,
    iter_entry_with_links,
    iter_forms,
    update_index_num,
)


class DBTest(TestCase):
    maxDiff = None

    def setUp(self):
        import random
        import string

        db_name = "".join(random.choices(string.ascii_letters, k=20))
        self.db_path = Path(f"build/{db_name}.db")
        self.conn = init_db(db_name)

    def tearDown(self):
        self.conn.close()
        self.db_path.unlink()

    def get_titles(self):
        return [title for _, title, *_ in iter_entries(self.conn)]

    def test_form_of_same_forms(self):
        insert_data(
            self.conn,
            "maldizer",
            0,
            "maldizer def",
            ["maldizer", "maldito", "malditos", "maldita", "malditas"],
        )
        insert_data(
            self.conn,
            "maldito",
            1,
            "maldito def",
            ["maldito", "maldita", "malditos", "malditas"],
            True,
            ["maldizer"],
        )
        create_indexes(self.conn)
        update_index_num(self.conn)
        self.assertEqual(self.get_titles(), ["maldizer"])
        self.assertEqual(
            list(iter_forms(self.conn)),
            [("maldita", 0), ("malditas", 0), ("maldito", 0), ("malditos", 0)],
        )

    def test_form_of_differen_forms(self):
        insert_data(self.conn, "dyke", 0, "dyke def", ["dyke", "dykes", "dike"])
        insert_data(self.conn, "dike", 1, "dike def", ["dike", "dikes"], True, ["dyke"])
        create_indexes(self.conn)
        update_index_num(self.conn)
        self.assertEqual(self.get_titles(), ["dyke"])
        self.assertEqual(
            list(iter_forms(self.conn)), [("dike", 0), ("dikes", 0), ("dykes", 0)]
        )

    def test_form_of_target_not_exist(self):
        insert_data(
            self.conn,
            "TACO",
            0,
            "TACO def",
            ["TACO"],
            True,
            ["Trump always chickens out"],
        )
        create_indexes(self.conn)
        update_index_num(self.conn)
        self.assertEqual(self.get_titles(), ["TACO"])

    def test_word_sort_order(self):
        insert_data(self.conn, "Book", 0, "Book", ["Book", "Books"])
        insert_data(
            self.conn, "book", 1, "book", ["book", "books", "booking", "booked"]
        )
        insert_data(self.conn, "apple", 2, "apple", ["apple", "apples"])
        update_index_num(self.conn)
        self.assertEqual(self.get_titles(), ["apple", "Book", "book"])
        self.assertEqual(
            list(iter_forms(self.conn)),
            [("apples", 0), ("booked", 2), ("booking", 2), ("Books", 1), ("books", 2)],
        )

    def test_title_not_in_target_forms(self):
        insert_data(
            self.conn,
            "flying colors",
            0,
            "flying colors",
            ["flying colors"],
            True,
            ["flying colours"],
        )
        insert_data(
            self.conn, "flying colours", 1, "flying colours", ["flying colours"]
        )
        update_index_num(self.conn)
        self.assertEqual(self.get_titles(), ["flying colours"])
        self.assertEqual(list(iter_forms(self.conn)), [("flying colors", 0)])

    def test_rm_bad_forms(self):
        insert_data(
            self.conn, "-isieren", 0, "-isieren", ["-isieren", "-isierend", "ich"]
        )
        for num in range(FORMS_LIMIT):
            insert_data(self.conn, str(num), num + 1, str(num), [str(num), "ich"])
        update_index_num(self.conn)
        delete_problematic_forms(self.conn)
        form_count = defaultdict(int)
        for form, _ in iter_forms(self.conn):
            form_count[form] += 1
        self.assertEqual(form_count["-isierend"], 1)
        self.assertEqual(form_count["ich"], FORMS_LIMIT)

    def test_form_of_target_fragment(self):
        insert_data(
            self.conn,
            "ír",
            0,
            "ír verb",
            ["ír"],
            ids=["Hungarian", "Hungarian:_to_write"],
        )
        insert_data(self.conn, "ír", 0, "ír adj", ["ír"])
        insert_data(
            self.conn,
            "írhat",
            1,
            "írhat",
            ["írhat", "írhatok"],
            True,
            ["ír#Hungarian:_to_write"],
            links=["ír#Hungarian:_to_write"],
        )
        self.conn.commit()
        create_indexes(self.conn)
        update_index_num(self.conn)
        delete_links(self.conn)
        insert_fragment_forms(self.conn)
        self.assertEqual(self.get_titles(), ["ír", "ír"])
        self.assertEqual(list(iter_forms(self.conn)), [("írhat", 0), ("írhatok", 0)])

    def test_link_id_form(self):
        with self.conn:
            insert_data(
                self.conn,
                "order",
                0,
                "order",
                ["order"],
                links=["scale#English:_size_or_scope"],
            )
            insert_data(
                self.conn,
                "scale",
                1,
                "scale",
                ["scale"],
                ids=["English", "English:_size_or_scope"],
            )
        update_index_num(self.conn)
        insert_fragment_forms(self.conn)
        self.assertEqual(
            list(iter_forms(self.conn)), [("scale#English:_size_or_scope", 1)]
        )

    def test_delete_id_links(self):
        with self.conn:
            insert_data(
                self.conn,
                "order",
                0,
                "order",
                ["order"],
                links=[
                    "scale#English",
                    "scale#English:_size_or_scope",
                    "scale#no_match",
                    "balance#French",
                ],
            )
            insert_data(
                self.conn,
                "scale",
                1,
                "scale noun",
                ["scale"],
                ids=["English", "Noun", "English:_size_or_scope"],
            )
            insert_data(
                self.conn,
                "scale",
                1,
                "scale verb",
                ["scale"],
                ids=["English", "Verb"],
            )
        update_index_num(self.conn)
        delete_links(self.conn)
        for _, html, links in iter_entry_with_links(self.conn):
            if html == "order":
                self.assertEqual(links, ["scale#English:_size_or_scope"])
                break

    def test_verb_form_of(self):
        insert_data(self.conn, "bay", 0, "bay noun", ["bay", "bays"])
        insert_data(self.conn, "bay", 0, "bay verb", ["bay", "bays", "baying", "bayed"])
        insert_data(self.conn, "bayed", 1, "bay verb form of", ["bayed"], True, ["bay"])
        create_indexes(self.conn)
        update_index_num(self.conn)
        form_count = defaultdict(int)
        for form, _ in iter_forms(self.conn):
            form_count[form] += 1
        self.assertEqual(form_count["bayed"], 1)

    def test_form_of_form_same_as_target_title(self):
        insert_data(
            self.conn, "cannelloni", 0, "cannelloni def", ["cannelloni", "cannellone"]
        )
        insert_data(
            self.conn,
            "cannellone",
            1,
            "cannellone def",
            ["cannellone", "cannelloni"],
            True,
            ["cannelloni"],
        )
        create_indexes(self.conn)
        update_index_num(self.conn)
        self.assertEqual(list(iter_forms(self.conn)), [("cannellone", 0)])

    def test_form_of_target_is_form_of(self):
        insert_data(self.conn, "sweetie", 0, "sweetie def", ["sweetie", "sweeties"])
        insert_data(
            self.conn,
            "sweety",
            1,
            "sweety def",
            ["sweety", "sweeties"],
            True,
            ["sweetie"],
        )
        insert_data(
            self.conn,
            "sweaty",
            2,
            "sweaty def",
            ["sweaty", "sweaties"],
            True,
            ["sweety"],
        )
        create_indexes(self.conn)
        update_index_num(self.conn)
        self.assertEqual(self.get_titles(), ["sweetie"])
        self.assertEqual(
            list(iter_forms(self.conn)),
            [("sweaties", 0), ("sweaty", 0), ("sweeties", 0), ("sweety", 0)],
        )

    def test_another_form_of_target_is_form_of(self):
        insert_data(
            self.conn,
            "red-teams",
            0,
            "red-teams verb",
            ["red-teams"],
            True,
            ["red-team"],
        )
        insert_data(
            self.conn,
            "red-team",
            1,
            "red-team verb",
            ["red-team", "red-teams", "red-teaming"],
            True,
            ["red team"],
        )
        insert_data(
            self.conn, "red team", 2, "red team noun", ["red team", "red teams"]
        )
        insert_data(
            self.conn,
            "red team",
            3,
            "red team verb",
            ["red team", "red teams", "red-team"],
        )
        create_indexes(self.conn)
        update_index_num(self.conn)
        self.assertEqual(self.get_titles(), ["red team", "red team"])
        self.assertEqual(
            list(iter_forms(self.conn)),
            [
                ("red teams", 0),
                ("red teams", 1),
                ("red-team", 1),
                ("red-teaming", 1),
                ("red-teams", 1),
            ],
        )

    def test_form_of_loop(self):
        insert_data(self.conn, "a", 0, "a", ["a", "a1", "a2"], True, ["b"])
        insert_data(self.conn, "b", 1, "b", ["b", "b1", "b2"], True, ["c"])
        insert_data(self.conn, "c", 2, "c", ["c", "c1", "c2"], True, ["a"])
        insert_data(self.conn, "d", 3, "d", ["d", "d1", "d2"], False)
        create_indexes(self.conn)
        update_index_num(self.conn)
        self.assertEqual(list(iter_forms(self.conn)), [("d1", 0), ("d2", 0)])

    def test_extra_forms_keep_existing_lookups(self):
        for definition, extra_forms in (
            ("hacer def 1", ["Hacerte", "Hacerla", "hacerse", "haciéndolo"]),
            ("hacer def 2", ["haciéndolo"]),
        ):
            insert_data(
                self.conn,
                "hacer",
                0,
                definition,
                ["hacer", "hace"],
                extra_forms=extra_forms,
            )
        insert_data(self.conn, "hacerte", 1, "form", ["hacerte"], True, ["hacer"])
        insert_data(self.conn, "Hacerse", 2, "Hacerse def", ["Hacerse"])
        insert_data(self.conn, "la", 3, "la def", ["la", "hacerla"])
        create_indexes(self.conn)
        update_index_num(self.conn)
        self.assertEqual(self.get_titles(), ["hacer", "hacer", "Hacerse", "la"])
        self.assertEqual(
            list(iter_forms(self.conn)),
            [
                ("hace", 0),
                ("hace", 1),
                ("hacerla", 3),
                ("hacerte", 0),
                ("hacerte", 1),
                ("haciéndolo", 0),
                ("haciéndolo", 1),
            ],
        )
