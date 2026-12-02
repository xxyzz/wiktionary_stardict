<?xml version="1.0" encoding="UTF-8"?>
<xsl:stylesheet
    version="3.0"
    xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
    xmlns:xs="http://www.w3.org/2001/XMLSchema"
    xmlns:myfn="https://github.com/xxyzz"
    expand-text="yes"
    exclude-result-prefixes="#all">

  <xsl:import href="../en/form_of.xsl"/>
  <xsl:include href="../image.xsl"/>
  <xsl:include href="../en/alt_forms.xsl"/>
  <xsl:include href="../en/conjugation.xsl"/>
  <xsl:include href="../en/headword.xsl"/>

  <xsl:template match="section" mode="language">
    <xsl:variable name="language" select="normalize-space(h2[1])" as="xs:string"/>
    <xsl:variable
        name="pos-sections"
        select=".//section[p/span[contains-token(@class, 'headword-line')] and ol]"/>
    <xsl:variable
          name="form-of-only" as="xs:boolean"
          select="boolean(every $li in $pos-sections/ol/li[myfn:is-gloss-li(.)]
                  satisfies myfn:is-form-of($li))"/>
    <xsl:variable
        name="headword-p"
        select="$pos-sections/p[span[contains-token(@class, 'headword-line')]]"/>
    <xsl:variable
        name="alt-forms"
        as="xs:string*"
        select="$pos-sections ! myfn:get-alt-forms(., $language)"/>
    <xsl:variable name="conj-forms" as="xs:string*">
      <xsl:apply-templates
          select=".//section[normalize-space((h4 | h5 | h6)[1]) =
                  ('Conjugation', 'Declension', 'Inflection', 'Mutation')]"
          mode="conj"/>
    </xsl:variable>
    <xsl:variable
        name="title-form"
        select="if (not(starts-with($title, 'Unsupported titles/') or
                contains($title, '/languages ')))
                then $title else ''"/>
    <xsl:variable
        name="unique-forms"
        select="distinct-values((myfn:headword-strong-forms($headword-p), $title-form,
                $alt-forms, myfn:headword-b-forms($headword-p), $conj-forms,
                myfn:li-alt-forms($pos-sections/ol//li[parent::ol]))
                [. != ''])"
        as="xs:string*"/>

    <xsl:variable name="definition">
      <section class="mw-parser-output" dir="ltr" lang="en">
        <link rel="stylesheet" href="/style.css"/>
        <script src="/Gadget-defaultVisibilityToggles.js"/>
        <xsl:apply-templates select="node()[not(self::h2)]" mode="clean-content"/>
      </section>
    </xsl:variable>

    <xsl:variable name="images" as="xs:string*">
      <xsl:sequence select="$definition//img/@src"/>
    </xsl:variable>

    <xsl:variable name="final-definition">
      <xsl:apply-templates select="$definition" mode="convert-img"/>
    </xsl:variable>

    <xsl:sequence
        select="map{'lang': $language,
                'forms': array{$unique-forms},
                'def': serialize($final-definition),
                'images': array{$images},
                'form_of_targets': array{if ($form-of-only) then
                  myfn:form-of-targets($pos-sections/ol/li) else ()},
                'form_of_only': $form-of-only,
                'ids': array{()},
                'links': array{()},
                'svg': array{myfn:get-svg-data($final-definition)}}"/>
  </xsl:template>

  <xsl:function name="myfn:is-gloss-li" as="xs:boolean">
    <xsl:param name="li" as="element(li)"/>
    <xsl:sequence
        select="boolean($li/node() and
                not(contains-token($li/@class, 'mw-empty-elt')) and
                not(($li|$li/i)[@data-mw and myfn:is-template(@data-mw, 'rfdef')]))"/>
  </xsl:function>

  <xsl:function name="myfn:li-alt-forms" as="xs:string*">
    <xsl:param name="li" as="element(li)*"/>
    <xsl:sequence
        select="$li/dl/dd/span[contains-token(@class, 'nyms') and
                contains-token(@class, 'alternative-form')]/
                span[@lang and not(contains-token(@class, 'tr'))]/normalize-space()"/>
  </xsl:function>

  <xsl:function name="myfn:form-of-targets" as="xs:string*">
    <xsl:param name="li" as="element(li)*"/>
    <xsl:sequence
        select="distinct-values(myfn:form-of-i-elements($li) ! normalize-space(.))
                [. != '']"/>
  </xsl:function>
</xsl:stylesheet>
