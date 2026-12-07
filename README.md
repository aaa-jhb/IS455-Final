# When Pokémon evolve and get heavier, do they slow down?

By **Haibo Jin, Weijun Zhang, and Falcon** · IS 445 Final Project

**Live app:** https://is455-final-2cywi8gs7pxkrq6rrzr8wb.streamlit.app/

Mostly, no. Of the 467 direct evolutions that gain weight, 395 (84.6%) also gain base Speed. The app lets you explore every evolution family, compare any two species and download the data behind each chart.

## What's in this repository

| Path | Contents |
|---|---|
| `app.py`, `evolution_visuals.py`, `style.css` | Part 3: the Streamlit app |
| `data/` | Species and evolution tables exported in Part 1, plus the PokéAPI license |
| `test_app.py` | Automated tests for the app |
| `part2/` | Part 2: the Jupyter dashboard notebook and its data |
| `LLM_USAGE.md` | AI-use disclosure |

## Run the app locally

Requires Python 3.12.

```sh
git clone https://github.com/aaa-jhb/IS455-Final.git
cd IS455-Final
python -m pip install -r requirements.txt
streamlit run app.py
```

Run the tests with `python test_app.py`.

## Open the Part 2 notebook

```sh
cd part2
python -m pip install pandas matplotlib==3.11.2 maidr==1.29.0 "bqplot<0.14" "ipywidgets<9" "jupyterlab<5"
jupyter lab FP2_dashboard.ipynb
```

## Data

All values come from [PokéAPI](https://github.com/PokeAPI/pokeapi) (BSD 3-Clause). Pokémon names and artwork are trademarks of Nintendo.
