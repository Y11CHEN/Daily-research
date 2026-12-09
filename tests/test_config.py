import importlib


def test_config_loads_required_keys(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-test")
    monkeypatch.setenv("RECIPIENT_EMAILS", "a@example.com")
    import config
    importlib.reload(config)
    assert config.GEMINI_API_KEY == "gemini-test"
    assert config.RECIPIENT_EMAILS == ["a@example.com"]


def test_parse_emails_strips_spaces_and_empty_items():
    import config
    assert config.parse_emails("a@x.com, b@y.com,") == ["a@x.com", "b@y.com"]
    assert config.parse_emails("") == []


def test_query_groups_have_topic_and_context():
    import config
    assert config.QUERY_GROUPS
    names = [g["name"] for g in config.QUERY_GROUPS]
    assert len(names) == len(set(names))
    for g in config.QUERY_GROUPS:
        assert g["topic"] and g["context"]


def test_research_profile_is_filled_in():
    import config
    assert len(config.RESEARCH_PROFILE.strip()) > 50


def test_venues_include_new_journals():
    import config
    assert config.VENUES["TIA"] == "IEEE Transactions on Industry Applications"
    assert config.VENUES["TSG"] == "IEEE Transactions on Smart Grid"
    assert "Exposition" in config.VENUES["APEC"]


def test_selection_defaults_match_spec():
    import config
    assert config.SELECTION == {
        "must_read_n": 3, "must_read_min": 7,
        "paper_min": 6, "paper_max": 8,
        "news_min": 6, "news_max": 5,
    }
    assert config.MAX_PAPER_CANDIDATES == 40
    assert config.MAX_NEWS_CANDIDATES == 20
    assert config.LOOKBACK_DAYS == 30
    assert config.ARXIV_LOOKBACK_DAYS == 3
    assert config.NEWS_LOOKBACK_DAYS == 2


def test_news_keywords_are_lowercase():
    import config
    assert all(k == k.lower() for k in config.NEWS_KEYWORDS)


def test_no_real_email_in_config_source():
    src = open("config.py", encoding="utf-8").read()
    assert "@gmail.com" not in src
