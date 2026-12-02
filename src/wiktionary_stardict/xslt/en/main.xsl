<?xml version="1.0" encoding="UTF-8"?>
<xsl:stylesheet
    version="3.0"
    xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
    xmlns:xs="http://www.w3.org/2001/XMLSchema"
    expand-text="yes"
    exclude-result-prefixes="#all">
  <xsl:output method="json" indent="no" encoding="UTF-8"/>

  <xsl:include href="../utils.xsl"/>
  <xsl:include href="../clean_koreader.xsl"/>
  <xsl:include href="config.xsl"/>
  <xsl:include href="pos.xsl"/>

  <xsl:variable name="title" select="html/head/title/text()" as="xs:string"/>

  <!-- https://en.wiktionary.org/wiki/Wiktionary:Entry_layout
       https://en.wiktionary.org/wiki/Wiktionary:Style_guide -->
  <xsl:template match="/">
    <xsl:choose>
      <xsl:when test="not(ends-with($title, '/translations'))">
        <xsl:variable name="results" as="map(*)*">
          <xsl:apply-templates
              select="html/body/section[normalize-space(h2[1]) = $allowed-languages]"
              mode="language"/>
        </xsl:variable>
        <xsl:sequence select="array{$results}"/>
      </xsl:when>
      <xsl:otherwise>
        <xsl:sequence select="array{()}"/>
      </xsl:otherwise>
    </xsl:choose>
  </xsl:template>

  <!-- Language section -->
  <xsl:template match="section" mode="language">
    <xsl:apply-templates
        select=".//section[p/span[contains-token(@class, 'headword-line')] and ol]"
        mode="pos">
      <xsl:with-param name="language" select="normalize-space(h2[1])"/>
    </xsl:apply-templates>
  </xsl:template>

  <!-- IPA key link -->
  <xsl:template match="sup[normalize-space() = '(key)']" mode="clean-content"/>

  <!-- Remove Template:maintenance line, also used in Template:ja-see -->
  <xsl:template
      match="(span|small)[contains-token(@class, 'maintenance-line')]"
      mode="clean-content"/>
  <!-- Remove Template:wikipedia Template:multiple images Template:rfc -->
  <xsl:template
      match="(div|table)[some $class in ('floatright', 'tmulti', 'maintenance-box')
             satisfies contains-token(@class, $class)]" mode="clean-content"/>
  <!-- Remove hidden node from Template:wikipedia inline -->
  <xsl:template
      match="*[contains-token(@class, 'interProject')]" mode="clean-content"/>
</xsl:stylesheet>
