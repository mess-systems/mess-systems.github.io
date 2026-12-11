# {{ .Title }} · {{ site.Title }}

Источник: {{ .Permalink }}
JSON: {{ .Permalink }}glossary.json
{{ range .Pages.ByTitle }}
## {{ .Title }}
{{ $alts := slice }}{{ if ne .Params.term_ru .Title }}{{ $alts = $alts | append .Params.term_ru }}{{ end }}{{ range .Params.aliases }}{{ $alts = $alts | append . }}{{ end }}
{{ with $alts }}Другие написания: {{ delimit . ", " }}
{{ end }}
{{ .RawContent | strings.TrimSpace }}
{{ with .Params.avoid }}
Не использовать: {{ delimit . ", " }}
{{ end }}
Страница: {{ .Permalink }}
{{ with .Params.sources }}
Источники:
{{ range . }}- {{ . }}
{{ end }}{{ end }}
{{ end }}
