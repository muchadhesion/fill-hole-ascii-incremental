---
status: open
deps: [tk-8x7zh8, tk-q8dsie, tk-16g13u5]
links: []
type: task
priority: 2
---
# TV remote input and on-screen hints

Approach:
- Left / Right opens the green / blue side's shop; the same direction again switches between shop and skills.
- Up / Down moves the selection, OK buys. Back closes the panel, or offers to exit if none is open.
- Everything works with arrows, OK and Back, as many Samsung remotes have no colour buttons. Where they exist, green and blue act as Left / Right.
- LG's pointer remote can click panel rows. Existing keyboard keys work on a desktop.
- Hints show remote buttons; speed controls are hidden unless a debug flag is set.
- The parity check keeps running with the terminal hints.
- Develop and test in the browser target (tk-16g13u5) with its remote simulator.
Open question (decide before starting): on a desktop, the arrow keys and Enter currently work Blue's panels, as in the terminal, and also report a remote press. Should they act only as the TV remote instead? Suggested: yes. Blue would keep i/k to move and 6-9 to buy directly, but would have no confirm key of its own.
Acceptance: the game is fully playable for both sides with only arrows, OK and Back; colour buttons and pointer clicks work; hints match the controls; the button table is in web/README.md.
