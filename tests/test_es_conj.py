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

    def test_participle_gender_number_forms(self):
        self.assertTransformEqual(
            """<!DOCTYPE html>
<html>
<head><title>tender</title></head>
<body>
<section><h2><a>Español</a></h2>
<section><h4>Verbo transitivo</h4>
<dl><dt>1</dt><dd>gloss</dd></dl>
</section>
<section><h4>Conjugación</h4>
<table><tbody>
<tr><th>Gerundio </th><td colspan="3"><a>tendiendo</a></td></tr>
<tr><th>Participio </th><td colspan="3"><a>tendido</a></td></tr>
</tbody></table>
</section>
</section>
</body>
</html>""",
            [
                {
                    "forms": [
                        "tender",
                        "tendiendo",
                        "tendido",
                        "tendida",
                        "tendidos",
                        "tendidas",
                    ]
                }
            ],
        )

    def test_two_participles(self):
        self.assertTransformEqual(
            """<!DOCTYPE html>
<html>
<head><title>imprimir</title></head>
<body>
<section><h2><a>Español</a></h2>
<section><h4>Verbo transitivo</h4>
<dl><dt>1</dt><dd>gloss</dd></dl>
</section>
<section><h4>Conjugación</h4>
<table><tbody>
<tr>
<th>Participio
</th>
<td colspan="3"><a href="/wiki/impreso" title="impreso"><span>impreso</span></a><sup>PART/ADJ</sup>, <a href="/wiki/imprimido" title="imprimido"><span>imprimido</span></a><sup>PART</sup>
</td></tr>
</tbody></table>
</section>
</section>
</body>
</html>""",
            [
                {
                    "forms": [
                        "imprimir",
                        "impreso",
                        "imprimido",
                        "impresa",
                        "impresos",
                        "impresas",
                        "imprimida",
                        "imprimidos",
                        "imprimidas",
                    ]
                }
            ],
        )

    def test_no_participle_forms_for_other_languages(self):
        self.assertTransformEqual(
            """<!DOCTYPE html>
<html>
<head><title>amare</title></head>
<body>
<section><h2><a>Italiano</a></h2>
<section><h4>Verbo transitivo</h4>
<dl><dt>1</dt><dd>gloss</dd></dl>
</section>
<section><h4>Conjugación</h4>
<table><tbody>
<tr><th>Participio </th><td colspan="3"><a>amato</a></td></tr>
</tbody></table>
</section>
</section>
</body>
</html>""",
            [{"forms": ["amare", "amato"]}],
        )
