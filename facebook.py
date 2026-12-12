# Provides Facebook Feed API features
#
# https://developers.facebook.com/docs/graph-api/reference/v2.0/post
import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Iterable
from urllib.parse import urlparse, parse_qs

from graph_api import iterate_api_responses, make_request, created_time_field_to_datetime, ResponseEntity


@dataclass
class FacebookPost(ResponseEntity):
    link: Optional[str]

    @staticmethod
    def from_api_entry(post: dict[str, str]):
        """
        Creates a dataclass instance out of Facebook API response

        https://developers.facebook.com/docs/graph-api/reference/v2.0/post#fields
        """
        return FacebookPost(
            message=post.get('message', ''),  # can be empty if just re-sharing a post
            permalink_url=post.get('permalink_url'),
            full_picture=post.get('full_picture'),
            created_time=created_time_field_to_datetime(post.get('created_time')),
            link=None
        )


def get_facebook_feed(feed_name: str, token: str, items_limit = None, year: int = None) -> Iterable[FacebookPost]:
    """
    Returns all posts from a given Facebook feed.

    Pass year= to restrict to a single calendar year.
    """
    logger = logging.getLogger('get_facebook_feed')
    logger.info(f'Getting the "{feed_name}" FB feed (year={year or "all"}) ...')

    # Page endpoints require a Page access token. A user / system user token gets rejected with
    # "This endpoint requires the 'pages_read_engagement' permission", so exchange it first
    # (when given a Page token already, this simply returns the same kind of token).
    # https://developers.facebook.com/docs/pages-api/getting-started#page-access-tokens
    token = make_request(f'/v25.0/{feed_name}', req_params={
        'fields': 'access_token',
        'access_token': token,
    })['access_token']

    # Use /posts (the Page's own posts) - /feed (which also includes posts by visitors)
    # is refused even with a Page token unless the app has the "Page Public Content Access" feature.
    # https://developers.facebook.com/docs/graph-api/reference/v25.0/page/feed
    # Maximum Posts:
    #  * The API will return approximately 600 ranked, published posts per year.
    #  * You can only read a maximum of 100 feed posts with the limit field.
    #    If you try to read more than that you will get an error message to not exceed 100.
    params = {
        'fields': ','.join(
            ['full_picture', 'message', 'created_time', 'shares', 'permalink_url', 'attachments{url}']
        ),
        'limit': 100,
        'access_token': token,
    }
    if year:
        params['since'] = int(datetime(year, 1, 1).timestamp())
        params['until'] = int(datetime(year + 1, 1, 1).timestamp())

    feed = iterate_api_responses(
        endpoint=f"/v25.0/{feed_name}/posts",
        req_params=params,
        items_limit=items_limit,
    )

    for entry in feed:
        logger.debug(f'Post: {entry}')

        try:
            # 'attachments': {'data': [{'url': 'https://l.facebook.com/l.php?u=https%3A%2F%2Ffare ...
            link = entry.get('attachments').get('data')[0].get('url')

            if '//l.facebook.com' not in link:
                raise KeyError

            # parse the outgoing link
            parsed = urlparse(link)
            link = parse_qs(parsed.query)['u'][0]

        except (KeyError, AttributeError):
            link = None

        post = FacebookPost.from_api_entry(entry)
        post.link = link

        yield post
