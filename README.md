# Stroud Commons website

Prototype of the new stroudcommons.org, live at https://cshimasaki.github.io/stroudcommons-site/. Search engines are asked not to index it. Illustrations, the sample directory entries and some links are placeholders.

## Editing the site (no coding needed)

Everything editors need is in **Pages CMS**: https://app.pagescms.org. Sign in, open the Stroud Commons project, and use the menu on the left:

- **Articles**: write, edit or unpublish articles. Tick *Draft* to save without publishing.
- **Homepage**: the headline, picture, questions people ask, "What we're building" statements, numbers, projects and the main "What's needed now" ask.
- **What's needed**: the smaller asks. Each one disappears from the site after its end date.
- **Directory**, **Partners and friends**, **Climbing Commons page**, **Contact page**, **Site settings**.

Saving makes a change in this repository, and GitHub rebuilds and republishes the site in about two minutes.

Tips for articles:

- To show a YouTube video, paste its link on a line of its own.
- Give each article a **Main picture** and a short **Picture description**. The picture goes at the top of the article and beside it in article lists. If the same picture is already in the article text, it isn't shown twice.
- Upload photos straight from a phone or camera. The site shrinks big photos automatically.
- An article's web address is made from its title when it's first saved, and doesn't change after that.
- Some older articles have photo captions, which the editor may show as a block of HTML code. Leave it as it is, or edit just the caption text inside it.

### Contact form

Every "contact us" button on the site opens the contact page (`/contact.html`). A button can pick the topic in advance: `/contact.html?about=housing` opens the form on Housing Commons. The topic codes are listed on the Contact page in the editor. Use these links in the editor wherever you'd otherwise put an email link.

Messages are sent by [Web3Forms](https://web3forms.com), which emails them on and doesn't keep a copy. They go to whichever address the form key was made for, meant to be hello@stroudcommons.org, which forwards to Dave. To switch the form on, or to change where messages go:

1. Go to https://web3forms.com, choose *Create Access Key*, and enter the address messages should go to.
2. Web3Forms emails the key to that address.
3. In Pages CMS, open **Contact page**, paste the key into **Form key** and save.

Until there's a key, the page says the form isn't switched on yet and shows the contact email from **Site settings** instead. The key isn't a secret: it can only send messages to that one address.

### Who can edit

Chik manages the project in Pages CMS by signing in with GitHub. Other editors, such as Dave, are invited by email from the project's *Collaborators* page. They sign in with that email address and don't need a GitHub account. Editors can change content and pictures but not the site's settings or design.

## How it's built

The site is built with [Eleventy](https://www.11ty.dev/) by `.github/workflows/build.yml` every time something changes on `main`.

- `src/stories/*.md`: one file per article (the site calls them articles; the files and the `/stories.html` address keep the old name). The file name is the article's address, the same as on the old WordPress blog.
- `src/_data/*.yml`: homepage text, asks, directory, partners, the Climbing Commons page and site settings.
- `src/_data/gtc_feed.json`: the latest Growing the Commons posts (see below).
- `src/*.njk`, `src/_includes/`: page templates.
- `src/styles.css`, `src/site.js`: shared look and behaviour.
- `src/assets/`: logo, illustrations, partner logos, story pictures (`stories/`) and new uploads (`uploads/`).
- `.pages.yml`: what Pages CMS shows editors.
- `eleventy.config.js`: build settings: story lists, dates, YouTube players and photo resizing.

To work on it locally: `npm install`, then `npm start` and open http://localhost:8080.

If the site moves to its own domain, nothing needs changing here: the build picks up the new address from GitHub Pages.

## Stories

The 34 Stroud posts from the old blog were imported in December 2026. Posts about the wider movement were left out: that writing now lives on the Growing the Commons blog.

Each article's main picture is its featured image from the old blog. The old festival site is offline, so the 27 speaker photos in "Come to the Festival of Commoning in Stroud, Sep 12 & 13" (2025) were recovered from the Internet Archive.

## Latest Growing the Commons posts

`tools/update_gtc_feed.py` reads the Growing the Commons Substack feed and saves the newest four posts to `src/_data/gtc_feed.json`, which the homepage and stories page show.

It runs every day at 1pm from Windows Task Scheduler on Chik's computer, as `pythonw tools/update_gtc_feed.py --publish`. Growing the Commons usually posts on Sunday at about 10:30am, with the occasional midweek post, so 1pm puts Sunday posts on the site the same day. The task gets the latest copy from GitHub, refreshes the file, and commits and pushes if there's a new post; GitHub then rebuilds the site. If the computer was off at 1pm, it runs as soon as it's back on. It skips the day if the folder has unsaved changes. The log is at `%LOCALAPPDATA%\StroudCommons\gtc-feed.log`.

It can't run on GitHub itself: Substack refuses requests from GitHub's servers.

## Partners and friends

The partners from the old website's homepage, with their logos in `src/assets/partners/`. They're listed on the partners page and as a strip of logos above the homepage footer. The descriptions are drafts for each partner to check.
