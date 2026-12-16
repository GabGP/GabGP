# profile-art

Renders the profile README's pixel art: `header.svg` (Path of Exile style HUD) and `footer.svg` (bonfire scene).
A GitHub Action runs it every day with fresh contribution stats.

```
python profile-art/header.py --style poe --stats stats.json -o header.svg
python profile-art/footer.py --variant souls,fire --hero warrior --stats stats.json -o footer.svg
```

Variants: `base`, or any mix of `souls`, `fire`, `runes` separated by commas.

- `souls`: counter with this year's contributions, plus this week's gain
- `fire`: bonfire size follows the last 7 days of commits
- `runes`: one glowing rune per active day in the last 30 days

Ferris is from `ferris_64.gif` (Ferris is public domain). Fonts are under the SIL Open Font License; see `assets/fonts`.
