# Putting the logo into the product

When the logo is for a product with a repository, the kit goes in there: the browser tab, the home-screen icon, the link
preview, the logo in the app's own header and sign-in page, the README. This page says where each delivered file goes
and how to find those places. The plugin's scripts only read a product's repository. The changes are made in a branch
of that repository, by hand or by Claude, and reach it through a pull request.

## 1. List the places

    python3 ${CLAUDE_SKILL_DIR}/scripts/logo-places.py <repo> --name "<Brand>"

It reads the repository's tracked files and prints each place with `path:line`:

| Group | What it finds | What to do there |
|---|---|---|
| Icon and logo files | `favicon.*`, `apple-touch-icon*`, web manifests with icons, PWA and app icons, `og-image*`, `logo*` | replace each with the delivered file of the same kind and size |
| Lines that point at them | `<link rel="icon">` (data-URIs too), apple-touch-icon, mask-icon, manifest, `og:image`, `twitter:card`, theme-color, an API docs page | point them at the new files; add what a page lacks (section 3) |
| Pages with no icon | a page with a `<head>` and no `<link rel="icon">` | give it the three icon links |
| README logos | an image in the first 30 lines of a README | the `<picture>` in section 2 |
| The name as text | the brand's name in a `<title>`, a heading, a nav or header link | a header or sign-in title that is only the name becomes the logo; a `<title>` stays text |
| Lists that decide what ships | a `.dockerignore` allowlist | add every new file the page points at, or it is a 404 once deployed |

It cannot see a logo drawn inline as SVG without a telling name, an image set by CSS (`background-image`), or a mobile
app's splash screen. Open each app's header, sign-in page, empty states and e-mail templates and look.

## 2. Where each delivered file goes

Step 7 renders the lockup's PNGs. The icon's come from one more call, and the touch icon gets the paper colour behind
it:

    bash ${CLAUDE_SKILL_DIR}/scripts/render.sh out/digital/icon.svg out/digital/ 180 192 512
    convert out/digital/icon-180.png -background '<paper>' -flatten out/digital/apple-touch-icon.png

| Delivered file | Goes to | Notes |
|---|---|---|
| `out/digital/favicon.ico` | the web root of every site and app as `/favicon.ico`, and `<link rel="icon" href="/favicon.ico" sizes="48x48">` | browsers that cannot read an SVG icon use it; a page without any link still asks for `/favicon.ico` |
| `out/digital/icon.svg` (or the favicon variant with a dark-theme style) | `<link rel="icon" type="image/svg+xml" sizes="any" href="...">` | a file or a data-URI; it stays sharp at every size |
| `out/digital/apple-touch-icon.png` | `/apple-touch-icon.png` and `<link rel="apple-touch-icon">` | iOS paints a transparent ground black, so this one gets a ground |
| `out/digital/icon-192.png`, `icon-512.png` | the `icons` array of `site.webmanifest` or `manifest.json` | only when the product already has a manifest |
| `out/identity/social/og-image.png` | the site's web root, and `<meta property="og:image" content="https://<host>/og-image.png">` with `og:image:width` 1200, `og:image:height` 630, and `<meta name="twitter:card" content="summary_large_image">` | the address must be absolute and its host must resolve |
| `out/identity/social/github-preview.png` | GitHub, not the repository: Settings > General > Social preview > Edit | Maintain or Admin role; public repositories, or a private one that had an image before |
| `out/digital/*-full.svg`, the reversed version | the app's header and sign-in page, as an inline SVG or an image, in place of the name written as text | one source file in the repository; copies in other apps are kept equal by a test |
| the lockup and its dark-ground version | the top of `README.md`: `<picture><source media="(prefers-color-scheme: dark)" srcset="brand/logo/logo-dark.svg"><img src="brand/logo/logo.svg" alt="<Brand>" width="320"></picture>` | GitHub shows the dark one in its dark theme |
| everything else (print, identity, mockups, guidelines) | a `brand/` folder with a short `brand/README.md` that says what is where | add `brand` to the root `.dockerignore`, so it stays out of the images |

Do not add icon files a product does not use: no manifest, PWA or Windows tile icons where there is no manifest. A page
that shows no icon at all gets the three links of the first rows; the pull request names each addition.

## 3. Places outside the repository

`logo-places.py` prints these at the end, because no file in the repository holds them:

- the sign-in page of an outside identity provider (Logto, Auth0, Keycloak, Entra ID, Cognito), set in its own admin;
- the API documentation page, when the framework serves its own icon (FastAPI's `/docs`, Swagger UI, Scalar): set
  its favicon option in code, or it keeps the framework's icon;
- GitHub's social preview and the organisation's avatars (GitHub, X, LinkedIn, Slack);
- app store listings;
- the host that serves `og:image`: a link preview shows no image until that address resolves;
- the two e-mail signature PNGs, which need a public address.

Tell the person which of these are left for them, with the file to use for each.

## 4. The pull request

Branch from the product's default branch. Commit the delivered files and the edits, run the product's own tests and
build, and look at every changed page in a browser: the tab icon in a light and a dark theme, the header, the sign-in
page, a link preview tester for `og:image`. Then open one pull request that lists what was replaced, what was added and
what is left outside the repository. Merge and deploy only when the person asks for it.
