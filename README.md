# Wall of Universities

[![Wall of Universities: a world map of the universities in the guide](assets/og.png)](https://servantsofknowledge.github.io/wall-of-universities/)

**The world's universities and research institutes on one map and one wall, each linked to its library and archive on the sister walls, with the open days, public lectures, festivals and free courses where anyone can meet them.**

It is a sister of **[Wall of Archives](https://servantsofknowledge.github.io/wall-of-archives/)**, **[Wall of Galleries](https://servantsofknowledge.github.io/wall-of-galleries/)**, **[Wall of Libraries](https://servantsofknowledge.github.io/wall-of-libraries/)** and **[Wall of Museums](https://servantsofknowledge.github.io/wall-of-museums/)**, and is built the same way: one static site, no account, no ads, works offline after the first visit.

## What you can do with it

| You want to… | Where to go |
|---|---|
| See every university and research institute on a world map, zoom into a city | **Map** |
| Browse hand-picked places by region, as a wall of boxes | **Wall** |
| Filter by kind: research, technology, medicine, agriculture, law, arts, theology, open, public, private | The chips under the tabs |
| Find open days, science festivals and lecture series this month and next | **Events** |
| Open a place: what it is known for, its treasure, its library and archive on the sister walls | Tap a box or a dot |
| Get a surprise, stamp a passport, find universities near you | **Surprise me**, **Passport**, **Map → Universities near me** |

Links are shareable: `#map`, `#events`, `#a-iisc` opens one hand-picked place, and `#q-Q123` opens any place by its Wikidata id.

## Data, all refreshed by GitHub Actions

- **The world map** (`data/world-universities.json`, `tools/world_universities.py`): every item on Wikidata that is a university (Q3918) or research institute (Q31855), or any subclass, with coordinates. Weekly, `.github/workflows/world-universities.yml`, which also adds cities and states (`places.py`), photos and websites (`photos.py`) and logos (`logos.py`). It ships empty: the first push to main fills it.
- **Library and archive links** (`data/links.json`): libraries and archives that Wikidata records as part of, or run by, each place. Same weekly job.
- **The wall** (`data/universities.json`, `tools/universities.py`): 108 hand-picked universities and institutes in 50 countries, from IISc, NLSIU, the Bhandarkar Oriental Research Institute and Visva-Bharati to Bologna, al-Qarawiyyin, CERN and UNAM. `SEE` links each to its library, archive, museum or gallery on the sister walls by hand.
- **News** (`data/news.json`, daily `news.yml`) and **photo copies** (`photo-copies.yml`, weekly) as on the other walls.

## Run it

Any static server: `python3 -m http.server` in this folder, then open http://localhost:8000. To publish, turn on GitHub Pages from the root of the main branch.

## Add a university or an event

Add a row to `A` (or an event to `DAYS`) in `tools/universities.py`, run `python3 tools/universities.py` (with the sister walls checked out next to this folder, it also checks the `SEE` ids), and open a pull request. Places added on Wikidata reach the map at the next weekly refresh.

## Licence

Code: MIT. Data: see [LICENSE-DATA.md](LICENSE-DATA.md).
