# Layout scripts run right after the markup they change

Every click in the docs is a page load, and the browser can paint the page before Material's bundle at the end of `<body>` has run.
A script that changes the layout later, from `extra_javascript` or on `DOMContentLoaded`, shows the page in its old layout first: the full nav tree, then the drilled rail, with the logo and the title moving (HWORKS-4002).
`DOMContentLoaded` also waits for every `defer` script, so the deferred analytics script stretched this to a second.

Load layout scripts in `extrahead` of `docs/overrides/main.html` and call them right after the block whose markup they change (`header`, `site_nav`, `container`), and keep third-party scripts `async`.
Material's theme toggle and repository version come from its bundle, so an empty `defer blocking="render"` script holds Chromium's first paint until the whole page is parsed; Firefox ignores it and can show one frame without them.
`custom.css` holds the space of the Copy for LLM button, which is added after the content, for a browser that paints while the content is still loading.
