# Graphic recordings

| Picture | Shows | Drawn by |
|---|---|---|
| [how-dr-thimble-remembers](how-dr-thimble-remembers.svg) | the loop from a chat to an answer and back | `board.py` |
| [how-a-team-remembers](how-a-team-remembers.svg) | what a team shares and what stays at home | `team_board.py` |

`python3 board.py` and `python3 team_board.py` write the SVGs; they need nothing but Python. `pen.py`
holds the marker and the hand-drawn letters (no font), `figures.py` what both pictures share, Dr. Thimble
included. The PNGs (3328 × 2048) are those SVGs in Google Chrome; render one again after a change:

```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --force-device-scale-factor=2 \
  --window-size=1664,1024 --screenshot=how-a-team-remembers.png "file://$PWD/how-a-team-remembers.svg"
```
