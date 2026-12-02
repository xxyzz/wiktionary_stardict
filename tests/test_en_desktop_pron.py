from utils import XMLTestCase


class EnDesktopPronunciationTestCase(XMLTestCase):
    edition = "en-desktop"

    def test_zh_pron_vsToggleElement(self):
        self.assertTransformEqual(
            """<!DOCTYPE html>
<html>
<head><title>大家</title></head>
<body>
<section><h2>Chinese</h2>
<section><h3>Pronunciation 1</h3>
<div class="standard-box zhpron">
<ul><li><span class="vsToggleElement" style="float: right;"></span></li></ul></div>
<section><h4>Adjective</h4>
<p><span class="headword-line"><strong class="Hani headword" lang="zh">大家</strong></span></p>
<ol><li>gloss</li></ol>
</section></section></section></body></html>""",
            [
                {
                    "def": """<section class="mw-parser-output" dir="ltr" lang="en">
<link rel="stylesheet" href="/style.css"/>
<script src="/Gadget-defaultVisibilityToggles.js"/>
<section><h3>Pronunciation 1</h3>
<div class="standard-box zhpron">
<ul><li><span class="vsToggleElement" style="float: right;"></span></li></ul></div>
<section><h4>Adjective</h4>
<p><span class="headword-line"><strong class="Hani headword" lang="zh">大家</strong></span></p>
<ol><li>gloss</li></ol>
</section></section></section>"""
                }
            ],
        )
