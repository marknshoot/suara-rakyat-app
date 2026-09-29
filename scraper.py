from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
from google_play_scraper import Sort, app, reviews
from google_play_scraper.exceptions import NotFoundError

wib = ZoneInfo("Asia/Jakarta")
page_size = 200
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


def fetch_reviews(app_id, start, end):
    start_dt = datetime.combine(start, time.min, wib)
    end_dt = datetime.combine(end + timedelta(days=1), time.min, wib)
    rows = []
    token = None
    while True:
        page, token = fetch_page(app_id, token)
        if not page:
            break
        for item in page:
            at = item["at"].astimezone(wib)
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
        if token is None:
            break
    frame = pd.DataFrame(rows, columns=columns).drop_duplicates("review_id").reset_index(drop=True)
    return frame
