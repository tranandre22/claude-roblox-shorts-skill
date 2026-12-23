# Lessons (update after each video)
- Walking characters: put the camera ahead of them (angle 40-50 for a left-to-right walk) or the face is lost.
- Two people of different heights: use `on` [x, y] with `height` about 3.0.
- Close shots of anyone with a raised arm: the hand can cover the face; use medium or full.
- Extras behind the subject make the town feel alive; 2 or 3 are enough.
- After a library change, `make.py <folder> --redo 0,12` re-renders only those shots; `--redo ""` keeps all frames. Without it, every shot is rendered again.
- Speed on the M1 Pro: about 1.6 frames/s, so 20 s of video takes 6 min and 150 s about 45 min. Rendering above 810x1440 or 16 samples looked the same and took 3-4 times longer.
- Sound: effects and music duck 8 dB under speech. Without it a third of the words were nearly masked.
- Gold or metal reflects the sky; keep metal values low.
