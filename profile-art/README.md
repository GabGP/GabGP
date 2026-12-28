# profile-art

Renders the profile README's pixel art: `header.svg` (Path of Exile style HUD) and `footer.svg` (bonfire scene).
A GitHub Action runs it every day with fresh contribution stats.

```
python profile-art/header.py --stats stats.json -o header.svg
python profile-art/footer.py --variant souls,fire --stats stats.json -o footer.svg
```

Variants: `base`, or any mix of `souls`, `fire`, `runes` separated by commas.

- `souls`: counter with this year's contributions, plus this week's gain
- `fire`: bonfire size follows the last 7 days of commits
- `runes`: one glowing rune per active day in the last 30 days

`visitors.py` draws both visitors. Ferris follows [Karen Rustad Tölva's design](https://rustacean.net) (public domain). The gopher is based on the [Go gopher](https://go.dev/blog/gopher), designed by Renée French and licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Fonts are under the SIL Open Font License; see `assets/fonts`.
