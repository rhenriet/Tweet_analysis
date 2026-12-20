import requests
import pandas as pd
import os
from dotenv import load_dotenv

# Charger les variables d'environnement depuis le fichier .env
load_dotenv()

# Récupérer la clé API depuis les variables d'environnement
API_KEY = os.getenv("TWITTER_API_KEY")


class CollectionError(Exception):
    """Erreur de collecte affichable sans exposer la réponse ni la clé."""


def get_all_tweets(username, max_tweets=10):
    provider = os.getenv("TWEET_ANALYSIS_PROVIDER", "twitterapi_io")
    if provider == "blipbird":
        base_url = "https://api.blipbird.com/twitter/user/last_tweets"
        key = os.getenv("BLIPBIRD_API_KEY", "").strip()
        if not key:
            raise CollectionError("BLIPBIRD_API_KEY manquante.")
    elif provider == "twitterapi_io":
        base_url = "https://api.twitterapi.io/twitter/user/last_tweets"
        key = API_KEY
    else:
        raise CollectionError("TWEET_ANALYSIS_PROVIDER inconnu.")

    seen = set()
    all_tweets = []
    cursor = ""
    page = 1
    while len(all_tweets) < max_tweets:
        params = {"userName": username, "cursor": cursor}
        if provider == "twitterapi_io":
            params["count"] = 50
        try:
            response = requests.get(base_url, headers={"X-API-Key": key}, params=params,
                                    timeout=30, allow_redirects=False)
            if response.status_code != 200:
                raise CollectionError(f"Collecte impossible (HTTP {response.status_code}).")
            data = response.json()
        except (requests.RequestException, ValueError):
            raise CollectionError("Échec de la requête ou réponse illisible.") from None

        result = data.get("data") if isinstance(data, dict) else None
        tweets = result.get("tweets") if isinstance(result, dict) else None
        if not isinstance(tweets, list) or not all(isinstance(t, dict) for t in tweets):
            raise CollectionError("Format de réponse inattendu.")
        if not tweets:
            print(f"📄 Page {page}: Aucun tweet trouvé")
            break
        page_original_tweets = []
        for tweet in tweets:
            if tweet.get("isReply", False):
                continue
            if tweet.get("retweeted_tweet") is not None and tweet.get("retweeted_tweet"):
                continue
            page_original_tweets.append(tweet)
            if len(all_tweets) + len(page_original_tweets) >= max_tweets:
                break
        
        all_tweets.extend(page_original_tweets)
        # Borner le nombre de pages payantes, même si tous les tweets sont des réponses.
        if provider == "blipbird" and page >= 3:
            break
        if not data.get("has_next_page", False) or len(all_tweets) >= max_tweets:
            break
        cursor = data.get("next_cursor", "")
        if not cursor or cursor in seen:
            raise CollectionError("Pagination interrompue, CSV inchangé.")
        seen.add(cursor)
        page += 1
    
    return all_tweets[:max_tweets]


def save_to_csv(tweets, username):
    data_dir = "./data"
    os.makedirs(data_dir, exist_ok=True)
    filename = f"{username}_tweets.csv"
    filepath = os.path.join(data_dir, filename)

    df = pd.DataFrame([{
        "id": tweet.get("id", ""),
        "date": tweet.get("createdAt", ""),
        "text": tweet.get("text", ""),
        "retweet_count": tweet.get("retweetCount", 0),
        "reply_count": tweet.get("replyCount", 0),
        "like_count": tweet.get("likeCount", 0),
        "quote_count": tweet.get("quoteCount", 0),
        "view_count": tweet.get("viewCount", 0),
        "bookmark_count": tweet.get("bookmarkCount", 0),
        "lang": tweet.get("lang", ""),
        "source": tweet.get("source", ""),
        "url": tweet.get("url", ""),
        "author_username": tweet.get("author", {}).get("userName", ""),
        "author_name": tweet.get("author", {}).get("name", ""),
        "author_followers": tweet.get("author", {}).get("followers", 0)
    } for tweet in tweets])
    
    df.to_csv(filepath, index=False, encoding="utf-8")
    print(f"{len(tweets)} tweets sauvegardés dans {filepath}")
    return filepath


def main(username = "elonmusk" , max_tweets = 10):   
    tweets = get_all_tweets(username, max_tweets) 
    if tweets:
        print(f"\n Résultat : {len(tweets)} tweets originaux récupérés pour @{username}")
        return save_to_csv(tweets, username)
        
    else:
        print("Aucun tweet original trouvé")
