# {{ .Title }} · {{ site.Title }}

{{ i18n "glossary_source_label" }}: {{ .Permalink }}
JSON: {{ .Permalink }}glossary.json
{{ range .Pages.ByTitle }}
## {{ .Title }}
{{ $alts := slice }}{{ $alt := or .Params.term_alt .Params.term_ru }}{{ if and $alt (ne $alt .Title) }}{{ $alts = $alts | append $alt }}{{ end }}{{ range .Params.aliases }}{{ $alts = $alts | append . }}{{ end }}
{{ with $alts }}{{ i18n "glossary_aliases" }}: {{ delimit . ", " }}
{{ end }}
{{ .RawContent | strings.TrimSpace }}
{{ with .Params.avoid }}
{{ i18n "glossary_avoid" }}: {{ delimit . ", " }}
{{ end }}
{{ i18n "glossary_page_label" }}: {{ .Permalink }}
{{ with .Params.sources }}
{{ i18n "glossary_sources" }}:
{{ range . }}- {{ . }}
{{ end }}{{ end }}
{{ end }}
