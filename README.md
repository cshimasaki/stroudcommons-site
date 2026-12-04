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

`tools/update_gtc_feed.py` reads the Growing the Commons Substack feed and refreshes the "Latest from the Growing the Commons blog" lists on the homepage and stories page.

It runs every day at 1pm from Windows Task Scheduler on Chik's computer, as `pythonw tools/update_gtc_feed.py --publish`. Growing the Commons usually posts on Sunday at about 10:30am, with the occasional midweek post, so 1pm puts Sunday posts on the site the same day. The task gets the latest copy from GitHub, refreshes the lists, and commits and pushes if there's a new post. If the computer was off at 1pm, it runs as soon as it's back on. It skips the day if the folder has unsaved changes. The log is at `%LOCALAPPDATA%\StroudCommons\gtc-feed.log`.

It can't run on GitHub itself: Substack refuses requests from GitHub's servers.

## Partners and friends

`partners.html` lists the partners from the old website's homepage, with their logos in `assets/partners/`. The homepage shows the logos in a strip above the footer. The descriptions are drafts for each partner to check.

This is a prototype for discussion. Illustrations, the sample directory entries and some links are placeholders. Search engines are asked not to index it.

Next step: turn this into the editable site (static site generator plus a simple web editing form), so non-technical editors can update it.
