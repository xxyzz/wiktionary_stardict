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

  <!-- KOReader doesn't support `var()` CSS function -->
  <xsl:template match="@style" mode="clean-content">
    <xsl:attribute
        name="style" select="replace(., 'var\([^,]+,\s*([^)]+)\s*\)', '$1')"/>
  </xsl:template>
</xsl:stylesheet>
