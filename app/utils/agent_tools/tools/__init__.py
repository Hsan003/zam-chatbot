import requests
import os

from core.config import get_config

config = get_config()


def serper_search(query: str, num_results: int = 5):
    print("web search :",query)
    print("api key: ",config.serper_api_key)
    url = "https://google.serper.dev/search"
    headers = {
        "X-API-KEY": config.serper_api_key,
        "Content-Type": "application/json",
    }
    payload = {"q": query, "num": num_results}

    resp = requests.post(url, headers=headers, json=payload)
    data = resp.json()

    # Extract only the useful info
    results = []
    if "organic" in data:
        for item in data["organic"][:num_results]:
            results.append({
                "title": item.get("title"),
                "link": item.get("link"),
                "snippet": item.get("snippet"),
            })
    print("web search results:", results)
    return results
