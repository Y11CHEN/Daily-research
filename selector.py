from db import normalize_title


def dedupe(records: list[dict], key: str, known_keys: set[str], known_titles: set[str]) -> list[dict]:
    seen_keys = set(known_keys)
    seen_titles = set(known_titles)
    out = []
    for r in records:
        k = r.get(key, "")
        t = normalize_title(r.get("title", ""))
        if (k and k in seen_keys) or (t and t in seen_titles):
            continue
        if k:
            seen_keys.add(k)
        if t:
            seen_titles.add(t)
        out.append(r)
    return out


def select_items(ranked: list[dict], must_read_n: int, must_read_min: int,
                 paper_min: int, paper_max: int, news_min: int, news_max: int) -> dict:
    scored = sorted((i for i in ranked if i["score"] is not None), key=lambda i: -i["score"])
    unscored_all = [i for i in ranked if i["score"] is None]

    must_read = [i for i in scored if i["score"] >= must_read_min][:must_read_n]
    taken = {i["id"] for i in must_read}
    remaining = [i for i in scored if i["id"] not in taken]

    papers = [i for i in remaining if i["kind"] == "paper" and i["score"] >= paper_min][:paper_max]
    news = [i for i in remaining if i["kind"] == "news" and i["score"] >= news_min][:news_max]
    # Cap papers and news separately so a paper-heavy day cannot push all news out.
    unscored = ([i for i in unscored_all if i["kind"] == "paper"][:paper_max]
                + [i for i in unscored_all if i["kind"] == "news"][:news_max])

    shown = taken | {i["id"] for i in papers + news + unscored}
    rest = [i for i in scored if i["id"] not in shown] + [i for i in unscored_all if i["id"] not in shown]

    return {"must_read": must_read, "papers": papers, "news": news, "unscored": unscored, "rest": rest}
