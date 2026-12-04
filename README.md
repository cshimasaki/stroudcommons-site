# Stroud Commons website

Prototype of the new stroudcommons.org, published with GitHub Pages so people can view it without an account.

- `index.html`: homepage
- `climbing.html`: Climbing Commons project page (the template for every project page)
- `stories.html`: all Stroud stories, by year, with topic filters
- `<story-name>/index.html`: one page per story, at the same address it had on the old WordPress blog
- `styles.css`, `site.js`: shared look and behaviour
- `assets/`: logo, placeholder illustrations and the stories' pictures (`assets/stories/`)

## Stories

The 34 Stroud posts from the old blog were imported with `tools/import_wordpress.py`. Posts about the wider movement were left out: that writing now lives on the Growing the Commons blog. Re-running the script rebuilds the story pages and the story lists on the homepage and the Climbing Commons page.

The 27 speaker photos in "Come to the Festival of Commoning in Stroud, Sep 12 & 13" (2025) couldn't be imported because the old festival site is offline.

## Latest Growing the Commons posts

`tools/update_gtc_feed.py` reads the Growing the Commons Substack feed and refreshes the "Latest from the Growing the Commons blog" lists on the homepage and stories page. Run it, commit and push, and the site republishes.

The GitHub Action meant to do this every morning (`.github/workflows/gtc-feed.yml`) is paused: Substack refuses requests from GitHub's servers. It needs to run somewhere Substack accepts, such as a computer at home, before it can be switched back on.

This is a prototype for discussion. Illustrations, the sample directory entries and some links are placeholders. Search engines are asked not to index it.

Next step: turn this into the editable site (static site generator plus a simple web editing form), so non-technical editors can update it.
