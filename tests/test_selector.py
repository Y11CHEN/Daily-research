from selector import dedupe, select_items

PARAMS = dict(must_read_n=3, must_read_min=7, paper_min=6, paper_max=8, news_min=6, news_max=5)


def _item(id_, kind, score):
    return {"id": id_, "kind": kind, "title": id_, "url": f"https://x/{id_}", "source": "s",
            "date": "", "score": score, "summary_zh": "", "relevance_zh": ""}


def test_dedupe_against_known_keys_and_titles():
    recs = [
        {"doi": "d1", "title": "Known DOI"},
        {"doi": "d2", "title": "Known: Title!"},
        {"doi": "d3", "title": "Fresh"},
    ]
    out = dedupe(recs, "doi", known_keys={"d1"}, known_titles={"knowntitle"})
    assert [r["doi"] for r in out] == ["d3"]


def test_dedupe_within_batch_by_title_across_sources():
    recs = [
        {"doi": "10.1109/x", "title": "Supercapacitor Backup for 800 V Data Centers"},
        {"doi": "arxiv:2612.1", "title": "Supercapacitor backup for 800-V data centers"},
        {"doi": "10.1109/x", "title": "Different title same doi"},
    ]
    out = dedupe(recs, "doi", known_keys=set(), known_titles=set())
    assert [r["doi"] for r in out] == ["10.1109/x"]


def test_dedupe_does_not_mutate_known_sets():
    known = {"d1"}
    titles = {"t"}
    dedupe([{"doi": "d2", "title": "New"}], "doi", known, titles)
    assert known == {"d1"} and titles == {"t"}


def test_must_read_top3_at_least_7_and_not_repeated():
    ranked = [_item("p1", "paper", 9), _item("n1", "news", 8), _item("p2", "paper", 7),
              _item("p3", "paper", 7), _item("n2", "news", 6)]
    sel = select_items(ranked, **PARAMS)
    assert [i["id"] for i in sel["must_read"]] == ["p1", "n1", "p2"]
    assert [i["id"] for i in sel["papers"]] == ["p3"]
    assert [i["id"] for i in sel["news"]] == ["n2"]


def test_must_read_requires_min_score():
    ranked = [_item("p1", "paper", 6), _item("n1", "news", 6)]
    sel = select_items(ranked, **PARAMS)
    assert sel["must_read"] == []
    assert [i["id"] for i in sel["papers"]] == ["p1"]
    assert [i["id"] for i in sel["news"]] == ["n1"]


def test_thresholds_and_caps_go_to_rest():
    ranked = [_item(f"p{i}", "paper", 6) for i in range(10)] + [_item("low", "paper", 5)]
    sel = select_items(ranked, **{**PARAMS, "must_read_min": 11})
    assert len(sel["papers"]) == 8
    rest_ids = [i["id"] for i in sel["rest"]]
    assert rest_ids == ["p8", "p9", "low"]


def test_unscored_are_separate_and_capped():
    ranked = [_item(f"u{i}", "paper", None) for i in range(20)] + [_item("p1", "paper", 8)]
    sel = select_items(ranked, **PARAMS)
    assert [i["id"] for i in sel["must_read"]] == ["p1"]
    assert len(sel["unscored"]) == 8
    assert sel["unscored"][0]["id"] == "u0"
    assert [i["id"] for i in sel["rest"]] == [f"u{i}" for i in range(8, 20)]


def test_unscored_news_not_crowded_out_by_papers():
    ranked = [_item(f"u{i}", "paper", None) for i in range(20)] + [_item(f"n{i}", "news", None) for i in range(3)]
    sel = select_items(ranked, **PARAMS)
    kinds = [i["kind"] for i in sel["unscored"]]
    assert kinds.count("paper") == 8 and kinds.count("news") == 3


def test_empty_input():
    sel = select_items([], **PARAMS)
    assert sel == {"must_read": [], "papers": [], "news": [], "unscored": [], "rest": []}
