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

## Deploy on Streamlit Community Cloud

1. Create a GitHub repository for the app and put the **extracted files** at the repository root. At the top level you should see `app.py`, `evolution_visuals.py`, `style.css`, `requirements.txt`, `LLM_USAGE.md`, `README.md`, `test_app.py` and `.gitignore`. Preserve `.streamlit/config.toml` and the three files under `data/`. Commit the files to the branch you intend to deploy.
2. Sign in to Streamlit Community Cloud and connect the GitHub account that can access the repository. Choose **Create app**, select the option to deploy a GitHub app and choose the actual repository and branch. Set **Main file path** to `app.py`. Under **Advanced settings**, select **Python 3.12** and deploy the app. [Streamlit deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)
3. Open the deployed app’s actual `streamlit.app` address in a signed-out browser. Check that selecting a different Eevee branch updates the stats, that **View chart code** shows and downloads the source and that the Data tab offers both CSVs.

## Submit the public app

For **Part 3.1**, enter the public Streamlit app URL in **Enter URL here**. The team chose Streamlit Community Cloud. The saved assignment PDFs specify a Hugging Face Streamlit Space and describe a URL-format check. Acceptance of a `streamlit.app` address has not been tested in PrairieLearn. For **Part 3.4**, apply the feedback, push the revision, and verify that the submitted URL opens it. The course also lists a forum post, peer feedback and an explanatory video.
