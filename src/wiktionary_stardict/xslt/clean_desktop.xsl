<?xml version="1.0" encoding="UTF-8"?>
<xsl:stylesheet
    version="3.0"
    xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
    xmlns:xs="http://www.w3.org/2001/XMLSchema"
    xmlns:map="http://www.w3.org/2005/xpath-functions/map"
    xmlns:myfn="https://github.com/xxyzz"
    expand-text="yes"
    exclude-result-prefixes="#all">

  <xsl:include href="clean.xsl"/>

  <!-- Create link -->
  <xsl:template match="a[myfn:is-bword-link(.)]" mode="clean-content">
    <xsl:variable
        name="new-href"
        select="(substring-after(@href, './') || '#') =>
                substring-before('#') => replace('_', ' ')"/>
    <xsl:copy>
      <xsl:apply-templates select="@* except @href" mode="clean-content"/>
      <xsl:attribute name="href" select="$new-href"/>
      <xsl:apply-templates select="node()" mode="clean-content"/>
    </xsl:copy>
  </xsl:template>
</xsl:stylesheet>
