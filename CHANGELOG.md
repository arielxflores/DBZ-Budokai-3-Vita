# Changelog

## 1.0

The first release.

- The game from the logos through the menus, Dragon Universe and Dueling, recompiled from the USA Greatest Hits
  release's executable (SLUS-20998); saving and loading to the memory card (`ux0:data/b3/mc0`).
- 16:9 fights and films; the menus stretched, or 4:3 with gold borders or black bars; the fight HUD unstretched.
- Vita Settings at the top of the game's Settings menu, in the game's own lettering, with a preview of the settings
  under the row and a page of their own; the game's own Screen page from it. The menu's rows: Vita Settings, Game
  Options, Controls, Save/Load, Sound, Voice Language.
- "Controller" is "Controls"; its page shows a PS Vita, its button lines to the Vita's buttons, and an L2 / R2 row
  (the rear touch pad's halves or the screen's) under Vibration.
- The PS2's buttons drawn as the Vita's in the game's pictures, and no PS2 in its memory card messages.
- Extras and cheats from Grognougnou's codes: all capsules, the Hyper Mode glow, and health, ki, fatigue, recovery,
  Ultimate Body and speed for each player.
- The films (the logo, the opening, the ending and the stage previews) as MP4 files through the Vita's video
  decoder, made from your own disc by `tools/movies/b3_movies.sh`.
- Dragon Universe's flight at full speed: its VU1 programs compiled (they ran in the interpreter before, at a frame
  or two a second), the land and sea drawn by the GPU as Infinite World's stages are, and the game stepping at its own
  60 a second while the pictures follow as fast as the Vita draws them (25-30 a second in the flight); the pause
  menu's music without dropouts.
- Goku's cel shading in the flight drawn exactly over his colours (no flickering patches).
- The flight's right stick with its up and down inverted.
- From the Infinite World port's build 267: an object no longer drawn black for a frame now and then.
- The disc image read whole, packed (`tools/port/discpack.py`) or in parts.
