from utils import XMLTestCase


class EnDesktopEtymologyTestCase(XMLTestCase):
    edition = "en-desktop"

    def test_keep_etymology_tree_style(self):
        self.assertTransformEqual(
            """<!DOCTYPE html>
<html>
<head><title>book</title></head>
<body>
<section><h2>English</h2>
<section><h3>Etymology 1</h3>
<span class="mw-empty-elt"><style></style></span>
<section><h4>Noun</h4>
<p><span class="headword-line"><strong class="Latn headword" lang="en">book</strong></span></p>
<ol><li>gloss</li></ol>
</section></section></section></body></html>""",
            [
                {
                    "def": """<section class="mw-parser-output" dir="ltr" lang="en">
<link rel="stylesheet" href="/style.css"/>
<script src="/Gadget-defaultVisibilityToggles.js"/>
<section><h3>Etymology 1</h3>
<span class="mw-empty-elt"><style></style></span>
<section><h4>Noun</h4>
<p><span class="headword-line"><strong class="Latn headword" lang="en">book</strong></span></p>
<ol><li>gloss</li></ol>
</section></section></section>"""
                }
            ],
        )
