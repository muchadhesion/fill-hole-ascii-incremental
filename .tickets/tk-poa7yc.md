---
status: open
deps: [tk-mb7g7h]
links: []
type: task
priority: 2
---
# TV app lifecycle: pause, resume and exit

Approach: pause the simulation when the app is hidden, resume without a catch-up burst, and exit through each platform's own API behind the platform interface from tk-16g13u5, in web/platforms/. Test pause and resume in the browser target first. Handle each platform's Back key code and Samsung key registration there.
Acceptance: hiding for a minute and returning continues from the same tick; exit works on both platforms and does nothing harmful in a desktop browser.
