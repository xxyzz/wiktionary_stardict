from utils import XMLTestCase


class EsConjTestCase(XMLTestCase):
    edition = "es"

    def test_add_conj_to_verb_section(self):
        self.assertTransformEqual(
            """<!DOCTYPE html>
<html>
<head><title>acontecer</title></head>
<body>
<section><h2><a>Español</a></h2>
<section><h4>Verbo intransitivo y terciopersonal</h4>
<dl><dt>1</dt><dd>gloss</dd></dl>
</section>
<section><h4>Sustantivo masculino</h4>
<dl><dt>2</dt><dd>gloss</dd></dl>
</section>
<section><h4>Conjugación</h4>
<table><tbody><tr>
<td><span class="movil">que yo<span> </span></span><a>hubiera</a><a> acontecido</a>, <a>hubiese</a><a> acontecido</a></td>
<td><a>aconteciera</a>, <a>aconteciese</a></td>
</tr></tbody></table>
</section>
</section>
</body>
</html>""",
            [
                {"forms": ["acontecer", "acontecido", "aconteciera", "aconteciese"]},
                {"forms": ["acontecer"]},
            ],
        )

    def test_inconformarse(self):
        self.assertTransformEqual(
            """<!DOCTYPE html>
<html>
<head><title>inconformarse</title></head>
<body>
<section><h2><a>Español</a></h2>
<section><h4>Verbo pronominal</h4>
<dl><dt>1</dt><dd>gloss</dd></dl>
</section>
<section><h3>Conjugación</h3>
<table><tbody><tr>
<td><span class="movil">que tú<span> </span></span>te <a>inconformaras</a>, te <a>inconformases</a></td>
<td><span class="movil">que tú<span> </span></span>te <a>hubieras</a><a> inconformado</a>, te <a>hubieses</a><a> inconformado</a></td>
</tr></tbody></table>
</section>
</section>
</body>
</html>""",
            [
                {
                    "forms": [
                        "inconformarse",
                        "inconformaras",
                        "inconformases",
                        "inconformado",
                    ]
                }
            ],
        )

    def test_weird_es_v_space(self):
        self.assertTransformEqual(
            """<!DOCTYPE html>
<html>
<head><title>acetificar</title></head>
<body>
<section><h2><a>Español</a></h2>
<section><h4>Verbo transitivo</h4>
<dl><dt>1</dt><dd>gloss</dd></dl>
</section>
<section><h4>Conjugación</h4>
<table><tbody><tr>
<td><span class="movil">que nosotros<span> </span></span><a title="hubiéramos">hubiéramos</a> <a title="acetificado">acetificado</a>, <a title="hubiésemos">hubiésemos</a> <a title="acetificado">acetificado</a></td>
</tr></tbody></table>
</section>
</section>
</body>
</html>""",
            [{"forms": ["acetificar", "acetificado"]}],
        )

    ES_V = """<span typeof="mw:Transclusion" about="#mwt1"
data-mw='{"parts":[{"template":{"target":{"wt":"es.v"}}}]}'></span>
<div about="#mwt1"><table><tbody>
<tr><th>Infinitivo</th><td>%s</td><td>haber</td></tr>
<tr><th>Gerundio</th><td>%s</td><td><a>habiendo</a><a> sido</a></td></tr>
</tbody></table></div>"""

    def get_results(self, body, lang="Español"):
        return self.transform_input(
            f"""<!DOCTYPE html>
<html>
<head><title>title</title></head>
<body>
<section><h2><a>{lang}</a></h2>
{body}
</section>
</body>
</html>"""
        )

    def pos(self, name):
        return f"<section><h4>{name}</h4><dl><dt>1</dt><dd>gloss</dd></dl></section>"

    def conj(self, *cells, html=""):
        return f"""<section><h4>Conjugación</h4>{html}
{self.ES_V % cells}</section>"""

    def add_pronouns(self, pronouns, *forms):
        return [form + p for form in forms for p in pronouns.split()]

    REFLEXIVE = "me te se nos os"
    ALL = REFLEXIVE + " le les lo la los las"

    def test_enclitic_forms(self):
        data = self.get_results(
            self.pos("Verbo transitivo") + self.conj("tender", "<a>tendiendo</a>")
        )[0]
        self.assertEqual(data["forms"], ["title", "tendiendo", "sido"])
        self.assertEqual(
            data["extra_forms"], self.add_pronouns(self.ALL, "tender", "tendiéndo")
        )

    def test_enclitic_forms_pronominal(self):
        for cells in (("atarse", "<a>atándose</a>"), ("", "<a>atándose</a>")):
            with self.subTest(cells=cells):
                data = self.get_results(
                    self.pos("Verbo pronominal") + self.conj(*cells)
                )[0]
                verb_forms = ["atar"] * (cells[0] != "") + ["atándo"]
                expected = self.add_pronouns(self.REFLEXIVE, *verb_forms)
                expected.remove("atándose")  # already in forms
                self.assertEqual(data["extra_forms"], expected)

    def test_enclitic_forms_cell_markup(self):
        # plain text, nested tags and several forms in one cell
        data = self.get_results(
            self.pos("Verbo transitivo")
            + self.conj("oír, <b>oir</b>", "<span><a>oyendo</a></span>, oyiendo")
        )[0]
        self.assertEqual(
            data["extra_forms"],
            self.add_pronouns(self.ALL, "oír", "oir", "oyéndo", "oyiéndo"),
        )

    def test_enclitic_forms_transitive_peer(self):
        transitive, intransitive = self.get_results(
            self.pos("Verbo transitivo")
            + self.pos("Verbo intransitivo")
            + self.conj("tender", "tendiendo")
        )
        self.assertIn("tenderlo", transitive["extra_forms"])
        self.assertEqual(
            intransitive["extra_forms"],
            self.add_pronouns(self.REFLEXIVE + " le les", "tender", "tendiéndo"),
        )

    def test_enclitic_forms_only_intransitive(self):
        for pos in ("Verbo intransitivo", "Verbo transitivo e intransitivo", "Verbo"):
            with self.subTest(pos=pos):
                data = self.get_results(
                    self.pos(pos) + self.conj("arriesgar", "arriesgando")
                )[0]
                self.assertIn("arriesgarlo", data["extra_forms"])

    def test_enclitic_forms_stop_at_next_etymology(self):
        etymology = "<section><h3>Etimología 2</h3><p>text</p></section>"
        first, second = self.get_results(
            self.pos("Verbo intransitivo")
            + etymology
            + self.pos("Verbo transitivo")
            + self.conj("tender", "tendiendo")
        )
        self.assertEqual(first["extra_forms"], [])
        self.assertIn("tenderlo", second["extra_forms"])

    def test_enclitic_forms_only_use_es_v_table(self):
        other_table = """<table><tbody><tr><th>Infinitivo</th><td>falar</td></tr>
<tr><th>Gerundio</th><td><a>falando</a></td></tr></tbody></table>"""
        data = self.get_results(
            self.pos("Verbo transitivo")
            + self.conj("hablar", "hablando", html=other_table)
        )[0]
        self.assertEqual(
            data["extra_forms"], self.add_pronouns(self.ALL, "hablar", "hablándo")
        )
        data = self.get_results(
            self.pos("Verbo transitivo")
            + f"<section><h4>Conjugación</h4>{other_table}</section>"
        )[0]
        self.assertEqual(data["extra_forms"], [])

    def test_no_enclitic_forms_in_other_languages(self):
        data = self.get_results(
            self.pos("Verbo transitivo") + self.conj("falar", "falando"), "Gallego"
        )[0]
        self.assertEqual(data["extra_forms"], [])

    def test_enclitic_forms_ignore_invalid_candidates(self):
        data = self.get_results(
            self.pos("Verbo transitivo")
            + self.conj("tender, !arse, 1arse", "tendiendo")
        )[0]
        self.assertEqual(
            data["extra_forms"], self.add_pronouns(self.ALL, "tender", "tendiéndo")
        )

    def test_enclitic_forms_ignore_nested_table(self):
        nested_table = """<table><tbody><tr><th>Infinitivo</th><td>falar</td></tr>
</tbody></table>"""
        data = self.get_results(
            self.pos("Verbo transitivo")
            + self.conj("tender" + nested_table, "tendiendo")
        )[0]
        self.assertEqual(
            data["extra_forms"], self.add_pronouns(self.ALL, "tender", "tendiéndo")
        )

    def test_enclitic_forms_peer_is_not_verb(self):
        data = self.get_results(
            self.pos("Adjetivo transitivo")
            + self.pos("Verbo intransitivo")
            + self.conj("tender", "tendiendo")
        )
        self.assertEqual(data[0]["extra_forms"], [])
        self.assertIn("tenderlo", data[1]["extra_forms"])

    def test_enclitic_forms_by_heading(self):
        no_direct_object = self.REFLEXIVE + " le les"
        for peer, pos, pronouns in (
            (True, "Verbo auxiliar", no_direct_object),
            (True, "Verbo impersonal", no_direct_object),
            (True, "Verbo intransitivo", no_direct_object),
            (True, "Verbo impersonal y transitivo", self.ALL),
            (True, "Verbo", self.ALL),
            (True, "Verbo pronominal", self.REFLEXIVE),
            (True, "Verbo transitivo y pronominal", self.ALL),
            (False, "Verbo pronominal", self.REFLEXIVE),
            (False, "Verbo transitivo y pronominal", self.ALL),
            (False, "Verbo auxiliar", self.ALL),
            (False, "Verbo impersonal", self.ALL),
        ):
            with self.subTest(peer=peer, pos=pos):
                results = self.get_results(
                    (self.pos("Verbo transitivo") if peer else "")
                    + self.pos(pos)
                    + self.conj("hacer", "haciendo")
                )
                self.assertEqual(
                    results[-1]["extra_forms"],
                    self.add_pronouns(pronouns, "hacer", "haciéndo"),
                )
                if peer:
                    self.assertEqual(
                        results[0]["extra_forms"],
                        self.add_pronouns(self.ALL, "hacer", "haciéndo"),
                    )
