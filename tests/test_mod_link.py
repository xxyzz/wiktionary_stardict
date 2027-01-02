import json

from utils import XMLTestCase


class ModLinkTestCase(XMLTestCase):
    def convert_links(self, html, links):
        self.link_xsl_exec.set_parameter(
            "data", self.proc.make_string_value(json.dumps(links, ensure_ascii=False))
        )
        return self.link_xsl_exec.transform_to_string(
            xdm_node=self.proc.parse_xml(xml_text=html)
        )

    def test_remove_id(self):
        self.assertXMLEqual(
            self.convert_links(
                """<p><a href="bword://nombre_de_pila#Español">nombre de pila</a>
<a href="bword://mano#Español">mano</a></p>""",
                [],
            ),
            """<p><a href="bword://nombre de pila">nombre de pila</a>
<a href="bword://mano">mano</a></p>""",
        )

    def test_keep_id(self):
        # the form added in `insert_fragment_forms()` also has "_"
        html = '<p><a href="bword://a_mano#Etimología_1">a mano</a></p>'
        self.assertXMLEqual(self.convert_links(html, ["a_mano#Etimología_1"]), html)
