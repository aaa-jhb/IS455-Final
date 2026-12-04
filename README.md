# When Pokémon evolve and get heavier, do they slow down?

By Haibo Jin, Weijun Zhang, and Falcon.

Of 467 direct evolutions that gain weight, 395 also gain base Speed. Open **Explore** and select a branch of Eevee’s family tree to compare the two species’ weight, Speed and five other base stats. The Findings chart compares Speed across 1,025 species. The Data tab includes both complete CSV tables and the PokéAPI license.

Each chart links to its PokéAPI data and the Python function that draws it. The **About** tab explains how the headline was checked against the parent and child measurements. The project repository holds the complete [AI-use disclosure](LLM_USAGE.md).

## Run locally

If you received `Part3_Streamlit.zip`, extract it and open a terminal in the folder containing `app.py`. From this directory with Python 3.12, run the following commands. The local app opens on the loopback address printed in your terminal.

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1
```

Run `python test_app.py` to check the bundled data, chart interactions, chart-source links and return navigation.

## Walk through the app

1. In **Findings**, ask whether an evolution that gains weight usually loses Speed. Of the 467 direct evolutions that gain weight, 395 also gain Speed (84.6%). The four bars below compare different species grouped by weight.
2. In **Explore → Evolution families**, select **Eevee → Jolteon** and then **Eevee → Vaporeon**. Eevee starts at 55 Speed. Jolteon reaches 130 and Vaporeon reaches 65. Use the tree or the **Direct evolution** selector, then check the values in the six-stat table.
3. Change **Evolution family** to **Onix**. Steelix gains 190 kg and loses 40 Speed points. Switch to **Species comparison** to compare two unrelated species: Electrode and Runerigus each weigh 66.6 kg, with Speed values of 150 and 30.
4. In **Data**, download the species and direct-evolution tables to check the counts. In **About**, check the 395 of 467 result, the Eevee → Jolteon example and the scope of the comparison.
