# studioallard.com

Site de Pierre-Anthony Allard (Studio Allard), publié sur Netlify (projet `studioallard1`) à chaque push sur `main`.

- `public/` : le site tel qu'il est en ligne (HTML statique, images optimisées, `_redirects`, `sitemap.xml`). C'est le seul dossier publié.
- `source/` : les pages d'origine issues de Claude Design (`*.dc.html`, avec `support.js`) et les images en qualité d'origine.
- `rendered/` : les pages pré-rendues (FR/EN) à partir de `source/`.
- `tools/` : les scripts qui fabriquent `public/` (pré-rendu, nettoyage, SEO, CSS mobile, page Éditions « Bientôt disponible »).

Page Éditions : masquée du sitemap et non indexée tant que la vente n'est pas ouverte.
