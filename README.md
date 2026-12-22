# llms.txt on developer sites

Which sites behind the 15,000 most-downloaded npm packages and the 15,000 most-downloaded PyPI packages publish an `llms.txt`. Measured in December 2026.

On sites with their own domain that answered, 754 of 2,088 (36%) have one. 701 keep it at the root and 53 in a folder such as `/docs/`.

## Files

| File | What it holds |
|---|---|
| `sites.csv` | 4,617 sites: which registry links to them, the best rank of a linked package, host type, and the result |
| `github-pages-projects.csv` | 784 project folders on `github.io`, tested at `/<project>/llms.txt` |
| `files.csv` | 726 different root files: size, title, summary, number of sections and links |
| `scripts/` | How the list was built and counted |

`llms_txt` in `sites.csv` is one of:

- `root`: a real text file at `/llms.txt`
- `folder`: none at the root, but one in `/docs/` or in the first folder of a linked page (see `folder_urls`)
- `no`: the site answered and had no such file at the places checked
- `refused`: the site blocked or rate-limited the request, so the result is unknown
- `no answer`: no response

`robots_blocks_an_ai_bot` is 1 when robots.txt blocks at least one of 18 named AI crawlers.

## Limits

- Read the Docs rate-limited the crawl, so nearly all of its sites are `refused`.
- An HTML page, an empty file or a copy of robots.txt at `/llms.txt` counts as `no`.
- A file kept anywhere other than the places above counts as `no`.
- The scripts read a crawl made with our own crawler and are here to show the rules, not as a one-command rerun.

If a site is listed wrong or has changed, please open an issue.

The article: https://scriptxeno.github.io/posts/llms-txt-adoption-developer-sites/ (from 10 February 2027)

## Licence

Code MIT. Data CC BY 4.0: cite "ScriptXeno, llms.txt on developer sites, December 2026" and link the article.
