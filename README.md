# Saturn

Saturn is a personal, open-source Chromium browser built on
[ungoogled-chromium](https://github.com/ungoogled-software/ungoogled-chromium-windows)
(Windows). This folder holds the tooling plus Saturn's own patches. Chromium's
source lives in the ungoogled checkout.

## Layout

| Path | What |
|---|---|
| `ungoogled-chromium-windows\` | ungoogled checkout (tag `157.0.8103.38-1.1`). Not part of this repo. |
| `ungoogled-chromium-windows\build\src\` | Chromium source, **a git repo** (see below) |
| `…\src\out\Default\` | official release build (ungoogled `build.py`) |
| `…\src\out\Dev\` | fast dev build (`dev-build.cmd`) |
| `saturn\patches\` | Saturn's patches (`git format-patch` files) + `series` |
| `saturn\scripts\rebrand_strings.py` | Chromium → Saturn in UI strings, keeps translations |
| `saturn\scripts\build_saturn.py` | wraps ungoogled's `build.py` with Saturn's steps |
| `saturn\dev.gn` | GN args for `out\Dev` |
| `dev-build.cmd` | incremental dev build → `build-dev.log` |
| `build-saturn.cmd` | full release build from a fresh ungoogled tag → `build-release.log` |
| `release-build.cmd` | release build (`chrome`, `mini_installer`) in the main tree's `out\Default` from the current patches → `build-release.log` |
| `watch-build.ps1` | progress meter: `watch-build.ps1 -Log build-dev.log` |

## Daily work (dev build)

```
dev-build.cmd                      # gn gen + ninja chrome, logs to build-dev.log
powershell -ExecutionPolicy Bypass -File watch-build.ps1 -Log build-dev.log
ungoogled-chromium-windows\build\src\out\Dev\chrome.exe --user-data-dir=C:\Users\ignit\saturn_dev\test-profile
```

`out\Dev` is `is_official_build=false`, component build, `symbol_level=1`, no
PGO/LTO, plus ungoogled's privacy flags. Edit `saturn\dev.gn`, not
`out\Dev\args.gn` (the script regenerates it). The first build takes a while;
after that only changed files rebuild. A dev build is slower at runtime than a
release build, so judge speed with the release build.

## How Saturn's changes are tracked

**Choice: a git repo inside `build\src` + exported patch files.**

- `build\src` is a git repo. Its first commit (tag `base-<ungoogled tag>`) is the
  pristine tree right after ungoogled's patches. `out\` is not tracked.
  Some third-party folders that are git repos of their own are recorded as
  gitlinks, not content; don't patch inside those.
- Saturn's work happens on branch `saturn`, **one commit per patch**, in
  `git commit` messages starting with `Saturn:`.
- The last commit, `Generated: rebrand_strings.py`, is script output and is not
  exported (it gets regenerated on every update).
- The commits are exported to `saturn\patches\` with `git format-patch`; that
  folder (plus scripts) is what this repo keeps and what release builds apply.

Why git and not quilt: git does diffs, rebases and 3-way merges for us, and
`git am --3way` copes with small upstream drift during monthly updates.

### Changing a patch / adding one

```
cd ungoogled-chromium-windows\build\src
git checkout saturn
# new patch: edit files, then
git commit -am "Saturn: <what>"
# fix an existing patch: commit with --fixup <sha>, then
git rebase -i --autosquash base-157.0.8103.38-1.1
```

Then re-export (keep the generated commit out; it is always last):

```
git rebase -i base-157.0.8103.38-1.1    # move/drop the Generated commit to the end if needed
del ..\..\..\saturn\patches\*.patch
git format-patch --zero-commit --no-signature -o ..\..\..\saturn\patches base-157.0.8103.38-1.1..HEAD~1
cd ..\..\..\saturn\patches && dir /b *.patch > series
```

Commit `saturn_dev` afterwards.

### Current patches

1. **0001 product branding** – `BRANDING` (product/company name → exe version
   info, installer), `chromium_install_modes.h` (user data in
   `%LOCALAPPDATA%\Saturn\User Data`, app id/ProgIDs). UI strings (window
   title, About, menus, default profile name "Your Saturn") come from
   `rebrand_strings.py`, which edits `chromium_strings.grd` /
   `components_chromium_strings.grd` and moves the ~46k translations to the
   new message ids so other languages keep working. Mentions of the Chromium
   *project* ("The Chromium Authors", "Chromium open source project") stay.
   The exe is still named `chrome.exe`.
2. **0002 saturn:// scheme** – `saturn://` is the visible name of `chrome://`.
   Internally pages are still `chrome://` so WebUI, permissions and policies
   are untouched. Typed input (`url_fixer.cc`) and browser navigations
   (`BrowserURLHandler`) map `saturn://` → `chrome://`; `url_formatter::FormatUrl`
   shows `chrome://` as `saturn://` everywhere URLs are displayed; the omnibox
   treats `saturn:` as a URL and suggests `saturn://` pages. 6 files, ~60 lines.
3. **0003 component build fix** – drops one export (`CordRepBtree::AddEdge<1>`)
   from abseil's x64 `.def` files; ungoogled's clang inlines it, so the
   `out\Dev` component build failed to link. Release builds don't use `.def`
   files. Drop this patch once upstream's `.def` matches again.
4. **0004 sidebar layout (phase 1)** – Arc-style sidebar built on Chromium's
   native vertical tabs (on by default, 258px). The toolbar (back/forward/
   reload, sidebar toggle, sliders = app menu, URL pill) moves into the
   sidebar; a 25px "Saturn" title bar; the page is a card with 10px margins and
   5px corners; dark-mode colors from the Figma design (sidebar #454545, title
   bar #161616, 38px tab rows, "New tab" row at 40%). Collapsing the sidebar
   (toggle or Ctrl+Shift+L) or fullscreen falls back to the stock layout.
   Sizes/colors live in `chrome/browser/ui/views/frame/saturn_sidebar_constants.h`.
5. **0005 sidebar phase 2** – while expanded, Chromium's pinned tabs become a
   3-column favorites grid (46px tiles, white 5%, no outline); a divider with
   **Clear** (closes today's unpinned tabs, opening a fresh tab first if
   nothing is pinned) and the New tab row sit between the grid and today's
   tabs. The header lives in `TabStripView` (`SetSaturnTodayHeader`) and is
   built in `vertical_tab_strip_region_view.cc`; collapsed, the stock rail and
   + button are unchanged. "Clear" is a hard-coded English string for now.
6. **0006 sidebar phase 3 (spaces, Pinned list)** – a space is a Chromium
   profile, so each space has its own cookies, favorites (pinned tabs) and
   Pinned list. The sidebar shows the space name ("Primary" for the initial
   profile) above the favorites; the Pinned list is the bookmark folder
   `Other bookmarks/Pinned` of that profile (click opens or switches to the
   page, right-click → Remove; tabs get "Add to Pinned list" in their context
   menu; helpers in `chrome/browser/ui/tabs/saturn_pinned_folder.h`). The
   bottom bar has Downloads, one dot per space (click switches: the target
   space's window takes this window's place and this one minimizes) and +
   (new space via the profile picker). Rename a space in its profile
   settings. Strings are hard-coded English for now.
7. **0007 sidebar matches Figma** (node 4126:990) – icons exported from Figma
   (`saturn\figma-icons\*.svg`, converted with `saturn\scripts\svg_to_icon.py`
   into `chrome/app/vector_icons/saturn_*.icon`); square buttons on white-5%
   tiles. The window gets a DWM **acrylic** backdrop (blurs what's behind it;
   needs Windows 11 with transparency effects on) and the sidebar is #161616
   at 80% over it; the title bar stays opaque. **Inter** and **JetBrains Mono**
   (`saturn\fonts`, OFL) ship in `saturn_fonts\` next to the binaries, are
   sideloaded into DirectWrite at startup, and Inter becomes the default UI
   font. The app menu opens from the bottom-left settings button; the
   sliders button opens site settings (page info); the URL pill drops the
   location icon and the bookmark star and gets a copy-link button; Figma
   window controls.
8. **0008 Figma-style text** – text is drawn like Figma/macOS instead of
   Windows' default: unhinted outlines, grayscale anti-aliasing (no ClearType
   color fringes), subpixel positioning, no contrast boost. Set in
   `ui/gfx/font_render_params_win.cc` (browser UI, GPU, renderer prefs) and
   blink's `win/font_platform_data_win.cc` (web pages); ignores the system
   ClearType settings.
9. **0009 sidebar polish** – sidebar text is Inter Medium 13px (14px since 0011); 5px between
   tabs; rows get white 5% on hover (active row 20%); the close button (Figma
   glyph, `saturn_close_tab.icon`) shows only on the hovered row, 5px from its
   right edge. The space name is gone; the divider and Clear show only while
   the cursor is over the sidebar; the sidebar and its toolbar no longer drag
   the window (only the title bar does). The URL pill (Figma 4097:356,
   `toolbar/saturn_url_pill.cc`) shows the domain ("youtube.com") and a copy
   button; `LocationBarView` stays laid out under it, invisible, so bubbles
   keep their anchors. Clicking the pill, Ctrl+L, or **New tab** opens a URL
   popup centered over the page (Enter navigates — New tab opens a tab only
   then; Esc or clicking away cancels). Closing the last tab leaves the window
   open on a blank page. Dragging a tab over the favorites shows an outlined
   empty tile and pins it on drop; over the Pinned list it shows an outlined
   row and moves the page into the list (the tab closes; the row reopens it).
10. **0010 Saturn store and spaces** – favourites and the Pinned list are
   Saturn links, not pinned tabs or bookmarks, kept in
   `<user data>/Saturn State.json` (`tabs/saturn_store.cc`), ready to sync to a
   Saturn account later. An item's tab is hidden from today's list; closing it
   (Ctrl+W closes at once) keeps the tile/row. Hover shows close (tab open) or
   remove (`saturn_remove_tab.icon`, tab closed). Spaces live in the store and
   switch inside the same window: tabs carry a space tag (saved in the session
   as tab extra data), today's list shows the current space only. "+" opens a
   New space popup: share cookies with the current space, or use its own
   persistent storage partition (`saturnspace/<id>`, e.g. a second Google
   account). No Chromium hover cards, no taskbar profile badge, X instead of
   the stop animation, lighter URL pill on hover, 8px under the pill, divider
   always visible (shortens when Clear shows). Pinned tabs and the bookmark
   Pinned folder are imported once.
11. **0011 square hovers, sound toggle, scrollbars** – every small icon button
   (toolbar, tab close, item close/remove, settings, +, sound) hovers with the
   copy button's rounded square, white 5% (`saturn::PaintSquareHover`), never
   a round ink drop; New tab gets the white 5% row hover. Tabs playing sound
   show a mute toggle (`saturn_sound_on/off.icon`, off is 50% in the icon) 7px
   after the favicon. Web scrollbars are overlay: a 5px white 60% line, no
   track or arrows (`ui/native_theme`). No bookmarks bar, no startup infobars
   (default browser prompt, unsupported flags), no separator or shadow box
   above the page. Sidebar at least 210px, text 14px, divider 15%, settings
   button uses the Saturn logo (`saturn_logo.icon`).
12. **0012 start page, Saturn menu** – `saturn://start`
   (`chrome/browser/ui/webui/saturn_start/`) is shown at launch, for new tabs
   (`chrome://newtab` is rewritten to it) and when the last tab closes: a
   see-through page (50% black over the window's acrylic; `ContentsWebView`
   drops its background for it) with a search box and the animated dot-art
   planet. Its files are in `resources/`; after editing them run
   `python saturn/scripts/gen_start_page.py`, which packs them into
   `saturn_start_page.h`. Search opens a new tab (so own-cookie spaces keep
   their partition) and closes the start page. `saturn::ShowMenu()`
   (`frame/saturn_menu.cc`) is the Saturn menu: 196px, acrylic + 60% #161616,
   30px rows with 20px icons (`saturn_menu_*.icon`), dividers, 30% disabled
   rows and submenus; it never takes activation. The Pinned list uses it:
   Copy Link, Rename Tab (custom name in the store), Mute/Unmute, Edit Pinned
   page (update to current URL / edit URL prompt via
   `ShowSaturnTextPrompt`), Duplicate, Move to (another space), Remove Pin.
   Dragging a tab shows the favourites' empty slot right away.
13. **0013 start page art and menu, folders, tab menus, Saturn menu** – the
   start page is every window's home: it replaces the blank tab when the
   last tab closes, is hidden from the tab list, and Ctrl+W on it asks first
   (`browser_commands.cc` calls `saturnCloseHint` in the page). Its art
   (`resources/start_tail.js`) is Saturn, lit by a sun that circles it
   (rings and planet shadow each other; stars orbit), or a black hole with a
   spinning, lensed disk. Right-click the page for its menu: art, 12 symbol
   styles, scale 1x-3x, light speed and position (wheel turns the light),
   background clear / gray #151515 / black; saved in `localStorage`. The
   search box blurs the art. Pinned list folders (store `Folder`, persisted
   as `folders`/`folder`): create, rename, open/close, drag in and out,
   collapse (keeps tabs) or delete with tabs; dragging a pinned tab below the
   divider unpins it. Context menus for tabs (`SaturnShowTabMenu`), the
   Pinned list, favourites and the empty sidebar (`SaturnStripMenuController`:
   New Folder, Edit Space, Sort tabs by name/domain/recent, Delete Space).
   The logo button and Alt+F/Alt+E open the Saturn menu (`SaturnMainMenu`):
   new tab/start page/window/incognito, Spaces, History, Downloads,
   Extensions, Developer, Print, Translate, Find, a zoom stepper, updates,
   GitHub, Settings, Close Saturn. `saturn::ShowMenu` rows use Inter Regular
   at 80%, 12px shortcuts, full-width dividers, and rise into place within
   0.4s while the box appears at once. Space dots get a hover pill and show
   the space name above. Zoom shows a percentage badge (`saturn::ShowBadge`)
   10px from the page's top right instead of the bubble. The title bar is 4px
   taller and translucent; DWM's own caption buttons and title are hidden
   (no `WS_SYSMENU`, `WTNCA_NODRAWCAPTION`), and Alt/F10 don't focus the
   hidden toolbar. Menu icons come from Tabler (`saturn/tabler-icons/`,
   converted with `saturn/scripts/tabler_to_icon.py` into
   `saturn_tb_*.icon`).
14. **0014 spaces editor, downloads, notifications, split view, command bar,
   undo** – Create / Edit Space (`saturn_space_editor`, `saturn_space_tool`,
   `space.html`): colour picker with duo presets, day/night, blur toggle,
   Tabler icons and emoji (`saturn_emoji`, slim emoji fonts); spaces overview.
   Downloads button and panel (`saturn_downloads`) and notifications with a
   preview (`saturn_notifications`). Inline tab rename, Saturn menus for
   toolbar buttons and the site menu, Offload tabs, Close Tabs Above / Below.
   Saturn's own split view (`saturn_split`, `saturn_split_panes`): 2-4 tabs
   in columns, rows or a grid, see-through resizable gaps, one merged sidebar
   row. Command bar (`saturn_command_bar`, Ctrl+T / New tab / Ctrl+L): pins,
   open tabs, history and search with inline fill-in. Ctrl+Z undoes the last
   10 tab actions (`saturn_undo`). Settings page groundwork
   (`saturn_settings_handler`, `settings/saturn_page`).
15. **0015 settings page, New tab choice, blank page** – `saturn://settings`
   with Saturn's sidebar (search, a "Saturn" group, one shared "Profile
   settings" group, Extensions and Flags links), General (default browser
   banner, data, new tab, page scale, PiP, spell check, version and GitHub
   update check, background) and Profiles and spaces pages; Inter and the
   Saturn palette in `settings_vars.css`. New tab can open the command bar,
   the start page or `chrome://start/blank.html` (see-through, 20% tint;
   `saturn.new_tab` local-state pref).
16. **0016 hidden/minimized sidebar, top bar modes, beta 1 defaults** –
   Ctrl+S / the toggle hide the sidebar (`saturn_sidebar_mode`: hovering the
   left edge slides it back, the page is clipped, not resized); the minimized
   58px sidebar (favorites and pinned folded behind a star and a pin,
   `saturn.minimized_fold`; space button; centered tabs with close on hover);
   Appearance > Top bar Default / Hidden / Expanded (`saturn.top_bar`; 46x40
   window buttons, revealed from the top-right corner when hidden); minimum
   window 1030x710; settings, password manager and menu restyles; emoji sets
   Windows, Fluent Flat (default) and Noto. Beta 1: `saturn/extensions`
   (Chromium Web Store, uBlock Origin; credits in its README) are installed
   into each new profile, Google is the default search engine, imported
   bookmarks become pinned tabs (optionally in an "Imported" folder), deleting
   a Saturn profile clears its storage partition, and the installer now ships
   `saturn_fonts\emoji` and `saturn_extensions`.

## Monthly update (release build)

When ungoogled-chromium-windows publishes a new tag:

```
build-saturn.cmd 158.0.xxxx.yy-1.1
powershell -ExecutionPolicy Bypass -File watch-build.ps1 -Log build-release.log
```

It clones the tag into `release\<tag>\` (download cache shared with the main
checkout), runs ungoogled's `build.py --tarball`, and in between:

1. makes `build\src` a git repo (base commit) and applies `saturn\patches\series`
   with `git am --3way`, then runs `rebrand_strings.py`;
2. copies `gn.exe` to `buildtools\win\` (V8 metagen needs it; otherwise ninja
   fails around 33%) and builds with `DEPOT_TOOLS_WIN_TOOLCHAIN=0`.

Output: `release\<tag>\build\src\out\Default\chrome.exe` and `mini_installer.exe`.
Each tree is large; delete old `release\` folders.

**If a patch no longer applies**, the log shows the `git am` failure. Fix it in
that tree: `cd release\<tag>\build\src`, resolve the files, `git add`,
`git am --continue`, then re-export the patches as above (base tag there is the
first commit) and rerun with a fresh folder. Then move dev work to the new tree.

## Build gotchas

- Raw ninja needs `VsDevCmd.bat -arch=x64` and `DEPOT_TOOLS_WIN_TOOLCHAIN=0`
  (both scripts do this).
- V8 metagen needs `gn.exe` in `build\src\buildtools\win\`.
- ungoogled prunes the checked-in `.tlb` files; `midl.py` then leaves 0-byte
  `.tlb` placeholders in `third_party\win_build_output` and asserts on them in
  any later build. Both scripts delete 0-byte `.tlb` files before ninja.
- Clang 23 can't build Chromium's precompiled headers, so `dev.gn` sets
  `enable_precompiled_headers=false` (official builds don't use PCH anyway).
- Python 3.12 at `%LOCALAPPDATA%\Programs\Python\Python312` with the `clang`
  pip package (for V8 metagen's libclang bindings).
