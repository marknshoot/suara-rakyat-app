from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
from google_play_scraper import Sort, app, reviews
from google_play_scraper.exceptions import NotFoundError

wib = ZoneInfo("Asia/Jakarta")
page_size = 200
max_fetch = 10000
columns = ["review_id", "at", "score", "content", "app_version", "thumbs_up", "replied"]


def fetch_page(app_id, token):
    page, nxt = reviews(app_id, lang="id", country="id", sort=Sort.NEWEST, count=page_size, continuation_token=token)
    return page, (nxt if nxt.token is not None else None)


def app_info(app_id):
    try:
        data = app(app_id, lang="id", country="id")
    except NotFoundError:
        return None
    return {"title": data["title"], "developer": data["developer"], "icon": data.get("icon"), "reviews": data.get("reviews")}


def fetch_reviews(app_id, start, end, on_progress=None, page_fetcher=None, limit=None):
    cap = max_fetch if limit is None else limit
    getter = page_fetcher or fetch_page
    start_dt = datetime.combine(start, time.min, wib)
    end_dt = datetime.combine(end + timedelta(days=1), time.min, wib)
    rows = []
    fetched = 0
    token = None
    oldest = None
    reached_start = False
    while fetched < cap:
        page, token = getter(app_id, token)
        if not page:
            reached_start = True
            break
        fetched += len(page)
        for item in page:
            at = item["at"].astimezone(wib)
            oldest = at if oldest is None or at < oldest else oldest
            if start_dt <= at < end_dt:
                rows.append(
                    {
                        "review_id": item["reviewId"],
                        "at": at,
                        "score": item["score"],
                        "content": item["content"] or "",
                        "app_version": item.get("appVersion"),
                        "thumbs_up": item.get("thumbsUpCount", 0),
                        "replied": bool(item.get("replyContent")),
                    }
                )
        if on_progress:
            on_progress(fetched, oldest)
        if (oldest is not None and oldest < start_dt) or token is None:
            reached_start = True
            break
    frame = pd.DataFrame(rows, columns=columns).drop_duplicates("review_id").reset_index(drop=True)
    return {"reviews": frame, "fetched": fetched, "hit_limit": not reached_start, "oldest_seen": oldest}
