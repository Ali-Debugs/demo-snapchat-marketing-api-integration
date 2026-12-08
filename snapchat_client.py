import os
import time
import requests

from pathlib import Path
from urllib.parse import urlparse
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env", override=True)


class SnapchatClient:

    BASE_URL = "https://adsapi.snapchat.com/v1"

    def __init__(self):

        self.session = requests.Session()

        self.session.headers.update({
            "Authorization": (
                f"Bearer {os.environ['SNAPCHAT_ACCESS_TOKEN']}"
            ),
            "Accept": "application/json"
        })

    def get(self, endpoint, params=None):

        if endpoint.startswith("https://"):
            url = endpoint
        else:
            url = self.BASE_URL + endpoint

        parsed = urlparse(url)

        if (
            parsed.scheme != "https"
            or parsed.netloc != "adsapi.snapchat.com"
        ):
            raise ValueError("Invalid API URL")

        for attempt in range(5):

            response = self.session.get(
                url,
                params=params,
                timeout=60,
                allow_redirects=False
            )

            print(
                f"GET {response.url} "
                f"-> {response.status_code}"
            )

            if response.status_code in [
                429, 500, 502, 503, 504
            ]:

                if attempt == 4:
                    response.raise_for_status()

                retry_after = response.headers.get(
                    "Retry-After", ""
                )

                wait_time = (
                    int(retry_after)
                    if retry_after.isdigit()
                    else 2 ** attempt
                )

                print(f"Retrying after {wait_time}s")

                time.sleep(wait_time)

                continue

            if response.status_code != 200:
                raise RuntimeError(
                    f"HTTP {response.status_code}: "
                    f"{response.text}"
                )

            result = response.json()

            if result.get(
                "request_status", ""
            ).upper() != "SUCCESS":

                raise RuntimeError(result)

            return result

        raise RuntimeError("Maximum retries exceeded")

    def get_all(self, endpoint, collection, entity,
                params=None):

        records = []
        visited = set()

        next_link = endpoint

        while next_link:

            if next_link in visited:
                raise RuntimeError(
                    "Repeated pagination link"
                )

            visited.add(next_link)

            result = self.get(next_link, params)

            if collection not in result:
                raise ValueError(
                    f"Missing collection: {collection}"
                )

            for item in result[collection]:

                if item.get(
                    "sub_request_status", ""
                ).upper() != "SUCCESS":

                    raise RuntimeError(
                        f"Sub-request failed: {item}"
                    )

                records.append(item[entity])

            next_link = result.get(
                "paging", {}
            ).get("next_link")

            params = None

        return records