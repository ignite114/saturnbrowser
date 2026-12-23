# Bundled extensions

Installed into every new Saturn profile (`saturn_bundled_extensions.cc`);
copied next to `chrome.exe` as `saturn_extensions\`.

| File | Extension | Version | Source | Licence |
|---|---|---|---|---|
| `chromium-web-store.crx` | Chromium Web Store (installs and updates Chrome Web Store extensions) | 1.5.5.4 | https://github.com/NeverDecaf/chromium-web-store (release asset, unmodified) | MIT, `LICENSE-chromium-web-store.txt` |
| `ublock-origin.crx` | uBlock Origin | 1.78.0 | https://github.com/gorhill/uBlock (`uBlock0_1.78.0.chromium.zip`, unmodified, packed into a CRX by Saturn) | GPLv3, `LICENSE-ublock-origin.txt` |

uBlock Origin is no longer on the Chrome Web Store (Manifest V2), so Saturn
packs the upstream release itself. The packing key is kept outside this repo
(`%USERPROFILE%\.saturn-keys\ublock-origin.pem`); keep using the same key so
the extension ID stays the same across Saturn releases. To update: download
the new `uBlock0_<ver>.chromium.zip`, unzip, then
`chrome.exe --pack-extension=<dir> --pack-extension-key=<key.pem>`.
