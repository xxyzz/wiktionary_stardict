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
    <xsl:for-each select="$node//td">
      <xsl:sequence select="myfn:conj-td-forms(.)"/>
    </xsl:for-each>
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

  <!-- Infinitive and gerund with one attached pronoun: "devorarlo", "devorándolo".
       The conjugation table only has the "-se" forms. -->
  <xsl:function name="myfn:enclitic-forms" as="xs:string*">
    <xsl:param name="pos-section" as="element(section)"/>
    <xsl:variable name="table" select="myfn:es-v-table($pos-section)"/>
    <xsl:variable
        name="infinitives"
        select="myfn:conj-row-forms($table, 'Infinitivo')
                [matches(., '^[a-záéíóúüñ]*[aeií]r(se)?$')]"/>
    <xsl:variable
        name="gerunds"
        select="myfn:conj-row-forms($table, 'Gerundio')
                [matches(., '^[a-záéíóúüñ]*[aáeé]ndo(se)?$')]"/>
    <xsl:variable name="pos-words" select="myfn:pos-words($pos-section)"/>
    <xsl:variable
        name="pronominal"
        select="($pos-words = 'pronominal' and not($pos-words = 'transitivo'))
                or (some $form in ($infinitives, $gerunds)
                    satisfies ends-with($form, 'se'))"/>
    <!-- "lo" belongs to the transitive entry if both entries share the table -->
    <xsl:variable
        name="has-transitive-peer"
        select="$pos-words = ('intransitivo', 'auxiliar', 'impersonal')
                and not($pos-words = 'transitivo')
                and (some $peer in $pos-section/../section[dl]
                     [starts-with(myfn:heading(.), 'Verbo')
                      and myfn:pos-words(.) = 'transitivo']
                     satisfies myfn:es-v-table($peer) is $table)"/>
    <xsl:variable
        name="pronouns"
        select="'me', 'te', 'se', 'nos', 'os',
                if ($pronominal) then () else ('le', 'les',
                if ($has-transitive-peer) then () else ('lo', 'la', 'los', 'las'))"/>
    <xsl:sequence
        select="distinct-values(
                for $form in ($infinitives ! replace(., 'se$', ''),
                              $gerunds ! replace(., 'se$', '')
                              ! replace(., 'ando$', 'ándo')
                              ! replace(., 'endo$', 'éndo')),
                    $pronoun in $pronouns
                return $form || $pronoun)"/>
  </xsl:function>

  <!-- First cell of a row, it can have several forms: "a, b". Ignore nested tables. -->
  <xsl:function name="myfn:conj-row-forms" as="xs:string*">
    <xsl:param name="table" as="element(table)?"/>
    <xsl:param name="label" as="xs:string"/>
    <xsl:sequence
        select="$table/(tr | */tr)[normalize-space(th[1]) = $label]/td[1]
                ! string-join(.//text()[ancestor::table[1] is $table])
                ! tokenize(., ',') ! normalize-space()"/>
  </xsl:function>

  <!-- Conjugation table of the same etymology that is added by Template:es.v -->
  <xsl:function name="myfn:es-v-table" as="element(table)?">
    <xsl:param name="pos-section" as="element(section)"/>
    <xsl:variable
        name="next-etymology"
        select="$pos-section/following-sibling::section
                [starts-with(myfn:heading(.), 'Etimología')][1]"/>
    <xsl:sequence
        select="(($pos-section/section, $pos-section/following-sibling::section
                  [not($next-etymology) or . &lt;&lt; $next-etymology])
                 [myfn:heading(.) = 'Conjugación']//table[myfn:is-es-v(.)])[1]"/>
  </xsl:function>

  <xsl:function name="myfn:is-es-v" as="xs:boolean">
    <xsl:param name="table" as="element(table)"/>
    <xsl:sequence
        select="some $node in $table/ancestor-or-self::* satisfies
                ($node, $node[@about != '']/(preceding-sibling::* | following-sibling::*)
                 [@about = $node/@about])
                [@data-mw and myfn:is-template(@data-mw, 'es.v')]"/>
  </xsl:function>

  <xsl:function name="myfn:heading" as="xs:string">
    <xsl:param name="section" as="element(section)"/>
    <xsl:sequence select="normalize-space($section/(h3 | h4 | h5 | h6)[1])"/>
  </xsl:function>

  <xsl:function name="myfn:pos-words" as="xs:string*">
    <xsl:param name="section" as="element(section)"/>
    <xsl:sequence select="tokenize(lower-case(myfn:heading($section)), '[\s,]+')"/>
  </xsl:function>
</xsl:stylesheet>
