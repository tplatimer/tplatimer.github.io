# powell-latimer portfolio

## Build
    pip install pandas reportlab
    python build.py
The finished site is in `site/`. All links are relative, so it works at a repository subpath or a custom domain.

## Publish on GitHub Pages
1. Create a repository (name it `tplatimer.github.io` for https://tplatimer.github.io/).
2. Upload the *contents* of `site/` to the root of the main branch.
3. In Settings > Pages, deploy from the main branch, root folder.
4. For a custom domain: buy it, enter it under Settings > Pages, follow GitHub's DNS instructions, then enable Enforce HTTPS.

## Add or edit work
Page copy lives in `build.py` (the `p_...` functions). To add a project, write a new `p_name` function, add it to `PAGES` (and `PARENT`), create an `entry(...)` line, then rebuild.
Chart inputs are in `data/`. Everything in `data/` is synthetic and gets published.
