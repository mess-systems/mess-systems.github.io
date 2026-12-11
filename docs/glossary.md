# Glossary

The public glossary of mess.systems terms lives in `data/glossary/`, one YAML file per term. The file name is the term's slug and must match its `id`. Hugo builds everything else from these files:

| Output | URL |
|---|---|
| Index page with DefinedTermSet JSON-LD | `/ru/glossary/` |
| One page per term with DefinedTerm JSON-LD | `/ru/glossary/<slug>/` |
| Machine-readable JSON | `/ru/glossary/glossary.json` |
| The whole glossary as one Markdown file | `/ru/glossary/glossary.md` |
| Pointer for agents | `/llms.txt` |

Definitions are in Russian for now, so the section exists only under `/ru/`.

## Schema

| Field | Type | Meaning |
|---|---|---|
| `id` | string | Slug, same as the file name |
| `term` | string | Canonical term, usually the English name |
| `term_ru` | string | Russian form used in texts (may equal `term`) |
| `aliases` | list | Other accepted spellings and abbreviations |
| `definition` | string | Short plain definition in Russian, Markdown allowed |
| `avoid` | list | Wordings not to use; go to the Vale `reject.txt` |
| `prefer` | map | `wrong form: right form`; go to the Vale substitution rule |
| `broader` | list | Slugs of broader terms |
| `related` | list | Slugs of related terms |
| `sources` | list | URLs of primary sources the definition is based on |
| `topics` | list | Free-form topic tags |

## Add a term

1. Create `data/glossary/<slug>.yaml` with all fields above. Write the definition only from sources you opened, and list them in `sources`.
2. Run `hugo --gc --minify` and open `/ru/glossary/<slug>/`.
3. Run `python3 scripts/glossary_vale.py public/ru/glossary/glossary.json` to refresh the Vale vocabulary, and commit the changed files under `styles/`.

## Link a term from a post

```
{{</* glossary_tooltip text="lazy loading" term_id="lazy-loading" */>}}
```

The shortcode renders a link to the term page with the definition as a tooltip. The build fails if `term_id` is unknown.
