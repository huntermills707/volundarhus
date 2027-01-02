# Theme backlog

Goal: turn this site's look (frosted panes over an animated p5.js backdrop) into
a standalone, documented Hugo theme, with volundarhus.com as its first user.

Approach: build each feature here behind config, then extract. Every item should
leave the live site working. Size: S / M / L, relative.

## Order

| # | Item | Size | Depends on |
|---|------|------|------------|
| 1 | Footer gap | S | – |
| 2 | Social links on resume | S | – |
| 3 | Color and pane variables | M | – |
| 4 | Light mode and toggle | M | 3 |
| 5 | Swappable p5.js backdrop | L | 3; 4 for light/dark sketches |
| 6 | Remove site-specific assumptions | M | 3–5 |
| 7 | Extract the theme | M | 6 |
| 8 | Docs and demo site | M | 7 |

## Phase 1: quick fixes

### 1. Footer gap (S) – done
The footer pane stopped 10px above the bottom of the window, from Coder's
`.footer { margin-bottom: 1rem }`.

- [x] Set the margin to 0 in `custom.scss`; use padding if the text needs room.
- [x] Mermaid posts: keep its hidden tooltip from adding 6px below the footer.
- [x] Done when the pane touches the window bottom on home, a long post and the
      404 page, on desktop and mobile.

### 2. Social links on resume (S) – done
- [x] Reuse `home/social.html` in `layouts/resume/single.html`, so links still
      come only from `[[params.social]]`.
- [x] Un-scope the styles: they only matched `.centered .about ul.social-card`.
- [x] Make it a front matter switch (e.g. `showSocial: true`) for any page.
- [x] Remove `content/resume/_index.md` (confirmed unused: the built site
      is identical without it).

## Phase 2: theming

### 3. Color and pane variables (M)
Covers "text color easy to change" and "frosted panes easy to change".
`custom.scss` hard-codes its colors (`#79c0ff` appears 13 times), and the
background navy is repeated in the SCSS, the sketch and the Mermaid config.

- [ ] Define CSS custom properties, one set per color scheme:
  - Color: `--bg`, `--text`, `--heading`, `--muted`, `--link`, `--accent`,
    `--border`, `--surface` (code, chips, cards), `--text-halo`
  - Pane: `--pane-tint`, `--pane-blur`, `--pane-shadow`, `--pane-border`,
    `--pane-radius`, `--pane-padding`
- [ ] Point `custom.scss` and Coder's own text, link and background colors at them.
- [ ] Use one pane mixin everywhere; nav and footer currently repeat the blur.
- [ ] Set them from `hugo.toml`, e.g. `[params.theme.dark] text = "#dadada"`
      and `[params.theme.pane] blur = "5px"`.
- [ ] Read Mermaid colors from the same variables.
- [ ] Done when text color and pane blur each change with one config line, and
      the default dark site looks the same as before.

### 4. Light mode and toggle (M)
Coder already has a light palette and a toggle, hidden here by
`hidecolorschemetoggle`. Forcing light today gives a gray page with smudged text:
the canvas paints navy and the text halo is navy.

- [ ] Choose a light palette; give panes a light tint so text stays readable.
- [ ] Extend the `body.colorscheme-dark` rules (tables, code, chips, dice grid).
- [ ] Code highlighting: `nord` is written inline, so switch to class-based
      Chroma styles with a light and a dark set.
- [ ] Re-render Mermaid on toggle. `solo_agentic_stack` also hard-codes diagram
      colors in its `classDef` lines.
- [ ] Toggle: light / dark / system. Replace Coder's `<a>` without an `href`
      with a real, labeled button that works from the keyboard.
- [ ] Fix two Coder script issues: an OS theme change overrides a saved choice,
      and the scheme is applied late, so the wrong one can flash on load.
- [ ] Check the resume logos and `render.svg` on light panes.
- [ ] Done when every page type passes WCAG AA contrast in both schemes.

## Phase 3: backdrop

### 5. Swappable p5.js backdrop (L)
Goal: drop a normal p5 sketch into `assets/sketches/`, set
`[params.backdrop] sketch = "name"`, and it works.

- [ ] Add a small runner that owns what every sketch needs: tagging and placing
      the canvas (today the sketch must add the `backgroundsketch` class itself),
      filling the window, and resizing.
- [ ] Keep the resize fixes from `mysketch.js` in the runner: size the canvas to
      the large viewport so mobile toolbars don't resize it, keep the last frame
      on a real resize, and tell sketches the old and new size so they can rescale.
- [ ] Support ordinary global-mode sketches (`setup` / `draw`) unmodified where
      possible, including fixed-size `createCanvas(400, 400)` and WEBGL.
- [ ] Expose the current theme colors and a theme-change event to sketches.
- [ ] Make page-to-page persistence optional; it is now built into `mysketch.js`.
- [ ] Keep sketches from breaking the page: handlers that return `false` can
      block clicks, scrolling or keys.
- [ ] Respect `prefers-reduced-motion`, and add `sketch = "none"` that does not
      load p5 (1 MB) at all.
- [ ] Per-page override in front matter, and config for the dimming behind
      articles (fixed at 0.5 opacity now).
- [ ] Port the four-wing attractor: theme-aware background, settings in config,
      remove the `Hello, world` log.
- [ ] Ship 2–3 more sketches of different kinds as proof: one plain 2D, one
      WEBGL, one unmodified third-party sketch with a compatible license.

Known limits to document: sketches with their own DOM controls, sound, or
several canvases. Stay on p5 1.x for now: p5 2.x drops `preload()`, which the
attractor and many existing sketches use.

## Phase 4: theme

### 6. Remove site-specific assumptions (M)
- [ ] Move to config: the job title and `about/` path in `head/extensions.html`,
      and the footer credits.
- [ ] Turn the "one pane per h2" split, now copied in two templates, into one
      partial with an on/off setting.
- [ ] Apply it by front matter or layout, not only `posts` and `resume`.
- [ ] Keep in this site: `d20_advantage_grid` and its styles, and the `app_demo`
      presets. Ship a generic `app_demo` without the d20 default icon.
- [ ] Move template text to `i18n` (posts filter, series navigation).

### 7. Extract the theme (M)
- [ ] Pick a name and create a new, independent repo (not a GitHub fork).
- [ ] Start from Coder's code: keep its MIT license and copyright notice, and
      add "Based on Coder" to the README.
- [ ] Merge in the local overrides and remove Coder features we won't support.
- [ ] Include p5's LGPL notice and credits for bundled sketches.
- [ ] No Sass needed: ship plain CSS so users don't have to install Dart Sass.
      Convert the mixins and Coder's SCSS (CSS variables from item 3 and native
      nesting cover most of it), and replace the Font Awesome Sass with its
      ready-made CSS. Done when the theme builds with standard (non-extended)
      Hugo and no `sass` on the PATH.
- [ ] Set a minimum Hugo version and test it in CI.
- [ ] Switch this site to the new theme. Done when only content, config and
      site-specific shortcodes remain here, with no visual changes.

### 8. Docs and demo site (M)
- [ ] `exampleSite/` with placeholder content covering every feature: math,
      Mermaid, code, tables, notices, series, resume, posts filter.
- [ ] Docs, written as pages of the demo: install, config reference, colors and
      panes, **adding your own sketch**, shortcodes.
- [ ] Live controls on the demo: switch sketch, scheme and pane settings.
- [ ] Deploy from CI, then add a README, screenshots and `theme.toml`, and
      submit to the Hugo themes site.

## Decisions made

- **Start from Coder in a new repo.** Keeps the parts that work (navigation,
  taxonomies, translations, comments) while leaving the base template, script
  and styles free to change. PaperMod, LoveIt, FixIt and DoIt were likewise
  based on earlier themes. The cost is copying upstream fixes over by hand.
  Rejected: layering on Coder (users depend on two themes, and its changes can
  break our overrides) and starting fresh (rebuilds ordinary features).

- **No Sass in the theme.** Dart Sass is a separate install, and Hugo's built-in
  LibSass is deprecated. This site keeps Dart Sass until it switches over.

## Decisions to make

- **Default scheme?** Recommend `auto` for the theme and `dark` for this site.
- **Theme name?** Needed by item 7.
