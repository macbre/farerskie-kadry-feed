# Provides a generic iterator over paged feeds from https://graph.facebook.com API,
# handling both Facebook and Instagram.
import dataclasses
import logging
from datetime import datetime
from time import strptime, sleep
from typing import Iterable

from requests import Session
from requests.exceptions import RequestException

# keep the HTTP session
http = Session()
http.headers['user-agent'] = 'py-facebook-feed'


@dataclasses.dataclass
class ResponseEntity:
    """
    Generic entity dataclass for Facebook posts and Instagram media
    """
    message: str
    permalink_url: str
    full_picture: str
    created_time: datetime

    def __repr__(self) -> str:
        return f'{self.message[0:96]}... ({self.created_time.isoformat()}) <{self.permalink_url}>'

    def dict(self) -> dict:
        return {
            k: str(v) if v is not None else None
            for k, v in dataclasses.asdict(self).items()
        }


def make_request(endpoint: str, req_params: dict, retries: int = 2) -> dict:
    logger = logging.getLogger('make_request')
    retry_wait = 1  # seconds

    while retries > 0:
        try:
            resp = http.get(f'https://graph.facebook.com/{endpoint.lstrip("/")}', params=req_params)
            resp.raise_for_status()

            # avoid hitting API rate limits
            # ERROR:make_request:API response: {"error":{"code":1,"message":"Please reduce the amount of data you're asking for, then retry your request"}}
            sleep(3)
            return resp.json()

        # Allow Ctrl+C to stop the script immediately, without waiting for retries
        except KeyboardInterrupt:
            raise

        except RequestException as ex:
            retries -= 1
            if retries == 0:
                logger.error(f'API request to {endpoint} failed: {ex.response.text}', exc_info=True)
                raise

            logger.warning(f'API request to {endpoint} failed, retrying ({retries} retries left) after {retry_wait}s: : {ex.response.text}', exc_info=True)

            sleep(retry_wait)
            retry_wait *= 2  # exponential backoff



def get_page_access_token(page: str, access_token: str) -> str:
    """
    Exchanges a user / system user access token for the Page access token of a given page.
    Page endpoints (e.g. /{page}/posts or the instagram_accounts field) require a Page token.
    When given a Page token already, this simply returns the same kind of token.

    https://developers.facebook.com/docs/pages-api/getting-started#page-access-tokens
    """
    return make_request(f'/v25.0/{page}', req_params={
        'fields': 'access_token',
        'access_token': access_token,
    })['access_token']


def iterate_api_responses(endpoint: str, req_params: dict, items_limit: int = None) -> Iterable[dict]:
    """
    Yields data items for all paged response of the given endpoint
    """
    logger = logging.getLogger('iterate_api_responses')
    logger.info(f'HTTP request to {endpoint} (with the items limit of {items_limit or "no limit"}) ...')

    items_counter = 0

    try:
        while True:
            resp_json = make_request(endpoint, req_params)
            logger.debug('API response: %r', resp_json)
            logger.debug('API paging: %r', resp_json.get('paging'))

            for item in resp_json.get('data', []):
                items_counter += 1
                yield item

                if items_limit and items_counter >= items_limit:
                    logger.warning(f'API returned {items_counter} items (limit: {items_limit}), leaving early')
                    return

            try:
                req_params['after'] = resp_json['paging']['cursors']['after']
                logger.debug('API next page (after) cursor: %r', req_params['after'])
            except KeyError:
                # no more pages to iterate over
                logger.info(f'API returned {items_counter} items')
                return

    except RequestException:
        # ERROR:iterate_api_responses:Iterating on /v25.0/FarerskieKadry/feed failed after processing 300 items
        logger.error(f'Iterating on {endpoint} failed after processing {items_counter} items')
        raise


# e.g. 2023-02-27T14:31:39+0000
DATE_FORMAT = '%Y-%m-%dT%H:%M:%S+0000'


def created_time_field_to_datetime(created_time: str) -> datetime:
    """
    Converts strings with times (as returned by Facebook's API) to Python's datatime

    e.g.  2023-02-27T14:31:39+0000
    """
    return datetime(*(strptime(created_time, DATE_FORMAT)[0:6]))
