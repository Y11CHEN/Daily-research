from unittest.mock import MagicMock, patch

from analyzer import analyze_trends, rank_items

ITEMS = [
    {"id": "p1", "kind": "paper", "title": "DAB for Supercapacitor", "text": "We propose a DAB. It works well.",
     "source": "TPEL", "url": "https://doi.org/x", "date": ""},
    {"id": "n1", "kind": "news", "title": "NVIDIA 800 VDC", "text": "NVIDIA explains 800 VDC. More text.",
     "source": "DCD", "url": "https://n/1", "date": "2026-12-08"},
]


def _client_returning(mock_cls, text):
    client = MagicMock()
    mock_cls.return_value = client
    client.models.generate_content.return_value = MagicMock(text=text)
    return client


@patch("analyzer.genai.Client")
def test_rank_items_merges_scores_in_input_order(mock_cls):
    _client_returning(mock_cls, '[{"id": "n1", "score": 9, "summary_zh": "新闻摘要", "relevance_zh": "Q1"},'
                                ' {"id": "p1", "score": 7, "summary_zh": "论文摘要", "relevance_zh": "Q2"}]')
    out = rank_items(ITEMS, "profile", "k", "m")
    assert [o["id"] for o in out] == ["p1", "n1"]
    assert out[0]["score"] == 7 and out[0]["summary_zh"] == "论文摘要" and out[0]["relevance_zh"] == "Q2"
    assert out[1]["url"] == "https://n/1"


@patch("analyzer.genai.Client")
def test_rank_items_coerces_and_clamps_scores(mock_cls):
    _client_returning(mock_cls, '[{"id": "p1", "score": "8", "summary_zh": "a", "relevance_zh": "b"},'
                                ' {"id": "n1", "score": 12, "summary_zh": "c", "relevance_zh": "d"}]')
    out = rank_items(ITEMS, "profile", "k", "m")
    assert out[0]["score"] == 8
    assert out[1]["score"] == 10


@patch("analyzer.genai.Client")
def test_rank_items_missing_and_unknown_ids(mock_cls):
    _client_returning(mock_cls, '[{"id": "p1", "score": 6, "summary_zh": "a", "relevance_zh": "b"},'
                                ' {"id": "zzz", "score": 10, "summary_zh": "fake", "relevance_zh": "fake"}]')
    out = rank_items(ITEMS, "profile", "k", "m")
    assert len(out) == 2
    assert out[1]["id"] == "n1" and out[1]["score"] is None
    assert out[1]["summary_zh"] == "NVIDIA explains 800 VDC."


@patch("analyzer.time.sleep")
@patch("analyzer.genai.Client")
def test_rank_items_retries_once_then_falls_back(mock_cls, mock_sleep):
    client = MagicMock()
    mock_cls.return_value = client
    client.models.generate_content.side_effect = Exception("quota")
    out = rank_items(ITEMS, "profile", "k", "m")
    assert client.models.generate_content.call_count == 2
    mock_sleep.assert_called_once_with(30)
    assert all(o["score"] is None for o in out)
    assert out[0]["summary_zh"] == "We propose a DAB."
    assert out[0]["relevance_zh"] == ""


@patch("analyzer.time.sleep")
@patch("analyzer.genai.Client")
def test_rank_items_retry_succeeds(mock_cls, mock_sleep):
    client = MagicMock()
    mock_cls.return_value = client
    client.models.generate_content.side_effect = [
        Exception("503"),
        MagicMock(text='[{"id": "p1", "score": 5, "summary_zh": "a", "relevance_zh": "b"}]'),
    ]
    out = rank_items(ITEMS, "profile", "k", "m")
    assert out[0]["score"] == 5


@patch("analyzer.genai.Client")
def test_rank_items_empty_input(mock_cls):
    assert rank_items([], "profile", "k", "m") == []
    mock_cls.return_value.models.generate_content.assert_not_called()


@patch("analyzer.genai.Client")
def test_rank_items_uses_given_model_and_profile(mock_cls):
    client = _client_returning(mock_cls, "[]")
    rank_items(ITEMS, "MY-PROFILE", "k", "gemini-x")
    kwargs = client.models.generate_content.call_args.kwargs
    assert kwargs["model"] == "gemini-x"
    assert "MY-PROFILE" in kwargs["contents"]
    assert "id: p1" in kwargs["contents"]


@patch("analyzer.genai.Client")
def test_analyze_trends_returns_text(mock_cls):
    _client_returning(mock_cls, "  趋势：DAB 走向宽电压范围。 ")
    text = analyze_trends([{"title": "A", "venue": "TPEL", "year": 2026}], [], "k", "m")
    assert text == "趋势：DAB 走向宽电压范围。"


@patch("analyzer.time.sleep")
@patch("analyzer.genai.Client")
def test_analyze_trends_handles_api_error(mock_cls, mock_sleep):
    client = MagicMock()
    mock_cls.return_value = client
    client.models.generate_content.side_effect = Exception("API error")
    text = analyze_trends([], [], "k", "m")
    assert "暂不可用" in text
