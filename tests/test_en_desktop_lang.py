from utils import XMLTestCase


class EnDesktopLanguageTestCase(XMLTestCase):
    edition = "en-desktop"

    def test_is_form_of_only(self):
        self.assertTransformEqual(
            """<!DOCTYPE html>
<html>
<head><title>books</title></head>
<body>
<section><h2>English</h2>
<section><h3>None</h3>
<p><span class="headword-line"><strong class="Latn headword" lang="en">books</strong></span></p>
<ol><li><span class="form-of-definition use-with-mention"><a>plural</a> of <span class="form-of-definition-link"><i class="Latn mention" lang="en"><a rel="mw:WikiLink" href="./book#English" title="book">book</a></i></span></span></li></ol>
</section>
<section><h3>None</h3>
<p><span class="headword-line"><strong class="Latn headword" lang="en">books</strong></span></p>
<ol><li><span class="form-of-definition use-with-mention"><a>third-person</a> <a>singular</a> <span class="inflection-of-conjoined">simple <a>present</a></span> <a>indicative</a> of <span class="form-of-definition-link"><i class="Latn mention" lang="en"><a rel="mw:WikiLink" href="./book#English" title="book">book</a></i></span></span></li></ol>
</section></section></body></html>""",
            [{"form_of_only": True, "form_of_targets": ["book"]}],
        )

    def test_not_form_of_only(self):
        self.assertTransformEqual(
            """<!DOCTYPE html>
<html>
<head><title>books</title></head>
<body>
<section><h2>English</h2>
<section><h3>None</h3>
<p><span class="headword-line"><strong class="Latn headword" lang="en">books</strong></span></p>
<ol><li><span class="form-of-definition use-with-mention"><a>plural</a> of <span class="form-of-definition-link"><i class="Latn mention" lang="en"><a rel="mw:WikiLink" href="./book#English" title="book">book</a></i></span></span></li>
<li>gloss</li></ol>
</section>
<section><h3>None</h3>
<p><span class="headword-line"><strong class="Latn headword" lang="en">books</strong></span></p>
<ol><li><span class="form-of-definition use-with-mention"><a>third-person</a> <a>singular</a> <span class="inflection-of-conjoined">simple <a>present</a></span> <a>indicative</a> of <span class="form-of-definition-link"><i class="Latn mention" lang="en"><a rel="mw:WikiLink" href="./book#English" title="book">book</a></i></span></span></li></ol>
</section></section></body></html>""",
            [{"form_of_only": False}],
        )

    def test_link_href(self):
        self.assertTransformEqual(
            """<!DOCTYPE html>
<html>
<head><title>sax</title></head>
<body>
<section><h2>English</h2>
<section><h3>None</h3>
<p><span class="headword-line"><strong class="Latn headword" lang="en">sax</strong></span></p>
<ol><li><a rel="mw:WikiLink" href="./saxe_blue#English" title="saxe blue">saxe blue</a></li></ol>
</section></section></body></html>""",
            [
                {
                    "def": """<section class="mw-parser-output" dir="ltr" lang="en">
<link rel="stylesheet" href="/style.css"/>
<script src="/Gadget-defaultVisibilityToggles.js"/>
<section><h3>None</h3>
<p><span class="headword-line"><strong class="Latn headword" lang="en">sax</strong></span></p>
<ol><li><a href="saxe blue" title="saxe blue">saxe blue</a></li></ol>
</section></section></section"""
                }
            ],
        )
