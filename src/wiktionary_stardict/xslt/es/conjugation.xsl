<?xml version="1.0" encoding="UTF-8"?>
<xsl:stylesheet
    version="3.0"
    xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
    xmlns:xs="http://www.w3.org/2001/XMLSchema"
    xmlns:myfn="https://github.com/xxyzz"
    expand-text="yes"
    exclude-result-prefixes="#all">

  <xsl:function name="myfn:conj-forms" as="xs:string*">
    <xsl:param name="node" as="node()"/>
    <xsl:param name="is-spanish" as="xs:boolean"/>
    <xsl:for-each select="$node//td">
      <xsl:variable name="forms" select="myfn:conj-td-forms(.)" as="xs:string*"/>
      <xsl:sequence select="$forms"/>
      <xsl:if test="$is-spanish and
                    normalize-space(preceding-sibling::th[1]) = 'Participio'">
        <xsl:sequence select="$forms ! myfn:participle-forms(.)"/>
      </xsl:if>
    </xsl:for-each>
  </xsl:function>

  <!-- The table lists only the masculine singular participle,
       add the Spanish feminine and plural forms: "tendido" -> "tendida",
       "tendidos", "tendidas". Other languages (Italian "amato" ->
       "amati") inflect participles differently. -->
  <xsl:function name="myfn:participle-forms" as="xs:string*">
    <xsl:param name="form" as="xs:string"/>
    <xsl:if test="ends-with($form, 'o')">
      <xsl:variable
          name="stem" select="substring($form, 1, string-length($form) - 1)"/>
      <xsl:sequence select="($stem || 'a', $form || 's', $stem || 'as')"/>
    </xsl:if>
  </xsl:function>

  <xsl:function name="myfn:conj-td-forms" as="xs:string*">
    <xsl:param name="td" as="element(td)"/>
    <xsl:for-each-group
        select="$td/a"
        group-adjacent="count(preceding-sibling::text()
                        [starts-with(normalize-space(.), ',')])">
      <xsl:sequence select="normalize-space(current-group()[last()])"/>
    </xsl:for-each-group>
  </xsl:function>
</xsl:stylesheet>
