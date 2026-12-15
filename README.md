# Super Tech planner: source

Plain (unencrypted) source for the password-locked page on the `main` branch. Keep this branch out of anything served publicly.

- `src/supertech_planner.html`: the planner (single self-contained page)
- `src/supertech_opt.py`: exact DP optimizer + self-test (`python3 supertech_opt.py 33800`)
- `src/build.mjs`: encrypts the page: `node build.mjs src/supertech_planner.html "<password>" index.html`, then commit `index.html` to `main`

Tech order, levels and defaults are in the `TECHS` list in both files and must be edited together.
