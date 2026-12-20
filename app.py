import streamlit as st
import pandas as pd
import os

from get_tweets import CollectionError, main
from extraction_information import extract
from structuration import structuration

def pipeline():
    if not main():
        return "Aucun nouveau tweet original. Analyse ignorée."
    extract()
    structuration()
    return "Analyse terminée."


st.title(" Analyse stratégique des tweets d'Elon Musk")

if st.button("Rafraîchir et analyser les tweets"):
    with st.spinner("Récupération et analyse en cours..."):
        try:
            st.info(pipeline())
        except CollectionError as exc:
            st.error(str(exc))

if os.path.exists('data/elonmusk_tweets_final.csv'):
    st.subheader("Tweets analysés")
    df_display = pd.read_csv('data/elonmusk_tweets_final.csv')
    st.dataframe(df_display)
else:
    st.info("Aucun fichier final trouvé. Cliquez sur le bouton pour lancer la génération.")