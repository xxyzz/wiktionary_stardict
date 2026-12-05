<?xml version="1.0" encoding="UTF-8"?>
<xsl:stylesheet
    version="3.0"
    xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
    xmlns:xs="http://www.w3.org/2001/XMLSchema"
    expand-text="yes"
    exclude-result-prefixes="#all">
  <xsl:output method="json" indent="no" encoding="UTF-8"/>

  <xsl:include href="../utils.xsl"/>
  <xsl:include href="../clean_desktop.xsl"/>
  <xsl:include href="../en/config.xsl"/>
  <xsl:include href="language.xsl"/>

  <xsl:variable name="title" select="html/head/title/text()" as="xs:string"/>

  <xsl:template match="/">
    <xsl:variable name="results" as="map(*)*">
      <xsl:apply-templates
          select="html/body/section[normalize-space(h2[1]) = $allowed-languages]"
          mode="language"/>
    </xsl:variable>
    <xsl:sequence select="array{$results}"/>
  </xsl:template>

  <!-- IPA key link -->
  <xsl:template match="sup[normalize-space() = '(key)']" mode="clean-content"/>

  <!-- Remove Template:maintenance line, also used in Template:ja-see -->
  <xsl:template
      match="*[contains-token(@class, 'maintenance-line')]" mode="clean-content"/>

  <!-- Remove hidden node from Template:wikipedia inline -->
  <xsl:template
      match="*[contains-token(@class, 'interProject')]" mode="clean-content"/>

  <xsl:template
      match="section[normalize-space((h3|h4|h5|h6)[1]) = ('Translations',
             'Further reading', 'References', 'Gallery', 'See also')]"
      mode="clean-content"/>

  <!-- Remove sound list -->
  <xsl:template
      match="li[table[contains-token(@class, 'audiotable')]]" mode="clean-content"/>

  <!-- Remove Template:multiple images, Template:rfc, Template:rfap -->
  <!-- Remove Template:wikipedia, Template:picdic, Template:number box
       Wiktionary:Picture dictionary, Template:chemical element box,
       Template:CSS image crop, Template:character info, Template:character image
       but keep Template:examples -->
  <xsl:template
      match="(div|table)[(some $class in ('tmulti', 'maintenance-box', 'request-box',
             'interproject-box', 'picdic-box', 'number-box', 'chemical-element-box',
             'was-wotd', 'catlinks', 'thumb', 'character-info')
             satisfies contains-token(@class, $class))]" mode="clean-content"/>

  <!-- Remove the first table in Template:Han etym -->
  <xsl:template
      match="table[contains-token(@class, 'zh-glyph') and
             contains-token(@class, 'vsSwitcher')]"
      mode="clean-content"/>
</xsl:stylesheet>
