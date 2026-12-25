---
status: open
deps: [tk-poa7yc]
links: []
type: task
priority: 2
---
# Package for Samsung (.wgt) and LG (.ipk)

Approach: manifests, icons and packaging scripts in web/platforms/tizen/ and web/platforms/webos/, using each vendor's command-line tools. Minimum versions: Tizen 6.0 and webOS 6.0 (2021 TVs). Keep signing certificates out of git.
Acceptance: one command builds both packages from the same web build; each README covers installing the tools, signing, and installing on a TV.
