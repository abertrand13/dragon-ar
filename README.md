# dragon-ar

A small dragon that guides you around in AR. One static page, no build step.

- The stops are the `STOPS` list near the top of the script in `index.html`.
- Computers open a simulator: walk with the arrow keys. `?sim` forces it, `?real` forces phone mode.
- `./ship.sh "what changed"` bumps the version and publishes.
- Anchoring: gear > "Record a test" on the phone saves a file. On a computer, "Replay a phone test" plays it back through the current code.
- `test/anchor.js` runs a fake AR walk in the page (`?test&sim`) and reports how far she moves and how often she is fully on screen.
