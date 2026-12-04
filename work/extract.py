import json
import os

import requests


def treat(path):
    url = "https://app.nanonets.com/api/v2/OCR/FullText"

    payload = {'urls': [path]}

    headers = {}

    try:
        response = requests.request("POST", url, headers=headers, data=payload,
                                    auth=requests.auth.HTTPBasicAuth(os.environ["NANONETS_API_KEY"], ''),
                                    timeout=30)
        return json.loads(response.text)["results"][0]["page_data"][0]["raw_text"]
    except (requests.RequestException, ValueError, KeyError, IndexError) as e:
        # the Tesseract passes can still read the ticket without Nanonets
        print(f"Nanonets OCR failed: {e!r}")
        return ''

