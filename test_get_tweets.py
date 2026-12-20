from contextlib import nullcontext
import os
import runpy
import sys
import unittest
from unittest.mock import Mock, patch

import get_tweets as tweets


@patch.dict(os.environ, {"TWEET_ANALYSIS_PROVIDER": "blipbird", "BLIPBIRD_API_KEY": "new"})
@patch.object(tweets.requests, "get")
class CollecteTests(unittest.TestCase):
    def test_originaux_et_curseur(self, get):
        get.return_value.status_code = 200
        get.return_value.json.side_effect = [
            {"data": {"tweets": [{"isReply": True}, {"retweeted_tweet": {"id": "1"}}]},
             "has_next_page": True, "next_cursor": "next"},
            {"data": {"tweets": [{"id": "2"}, {"id": "3"}]}, "has_next_page": True},
        ]
        self.assertEqual(tweets.get_all_tweets("desk", 1), [{"id": "2"}])
        first, second = get.call_args_list
        self.assertEqual(first.args[0], "https://api.blipbird.com/twitter/user/last_tweets")
        self.assertEqual(first.kwargs["headers"], {"X-API-Key": "new"})
        self.assertFalse(first.kwargs["allow_redirects"])
        self.assertEqual(second.kwargs["params"], {"userName": "desk", "cursor": "next"})

    def test_limite_de_trois_pages(self, get):
        get.return_value.status_code = 200
        get.return_value.json.side_effect = [
            {"data": {"tweets": [{"isReply": True}]}, "has_next_page": True, "next_cursor": c}
            for c in ("a", "b", "c")
        ]
        self.assertEqual(tweets.get_all_tweets("desk"), [])
        self.assertEqual(get.call_count, 3)

    @patch.object(tweets, "API_KEY", "legacy")
    def test_cles_separees(self, get):
        os.environ.pop("BLIPBIRD_API_KEY")
        with self.assertRaises(tweets.CollectionError):
            tweets.get_all_tweets("desk")
        get.assert_not_called()
        os.environ.pop("TWEET_ANALYSIS_PROVIDER")
        get.return_value.status_code = 410
        with self.assertRaisesRegex(tweets.CollectionError, "410"):
            tweets.get_all_tweets("desk")
        self.assertEqual(get.call_args.kwargs["headers"], {"X-API-Key": "legacy"})
        self.assertEqual(get.call_args.args[0], "https://api.twitterapi.io/twitter/user/last_tweets")

    def test_aucune_analyse_du_csv_precedent(self, get):
        st, extraction, structure = Mock(), Mock(), Mock()
        st.spinner.return_value = nullcontext()
        get.return_value.status_code = 429
        with patch.dict(sys.modules, {"streamlit": st, "extraction_information": extraction,
                                     "structuration": structure}), patch("os.path.exists", return_value=False):
            runpy.run_path("app.py")
        st.error.assert_called_once()
        extraction.extract.assert_not_called()
        structure.structuration.assert_not_called()

    @patch.object(tweets, "save_to_csv")
    def test_curseur_bloque_pas_de_csv_partiel(self, save, get):
        get.return_value.status_code = 200
        get.return_value.json.return_value = {
            "data": {"tweets": [{"id": "1"}]}, "has_next_page": True, "next_cursor": "repeat"
        }
        with self.assertRaises(tweets.CollectionError):
            tweets.main()
        self.assertEqual(get.call_count, 2)
        save.assert_not_called()
