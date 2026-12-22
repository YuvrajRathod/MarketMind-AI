
import re

import httpx
from bs4 import BeautifulSoup

from marketmind_ai.tools.gmp_tools import GMP_URL, HEADERS


def inspect_gmp_source():

    response = httpx.get(
        GMP_URL,
        headers=HEADERS,
        timeout=20,
        follow_redirects=True,
    )

    response.raise_for_status()

    soup = BeautifulSoup(
        response.text,
        "html.parser",
    )

    print("Final URL:", response.url)
    print("Status:", response.status_code)

    print("\n--- TABLE HEADERS ---")

    for table in soup.find_all("table"):
        print([
            th.get_text(" ", strip=True)
            for th in table.find_all("th")
        ][:20])

    print("\n--- SAMPLE DATA ROW ---")

    for row in soup.select("table tr"):
        if row.find("td"):
            print(str(row)[:5000])
            break

    print("\n--- GMP RELATED ATTRIBUTES ---")

    matches = []

    for tag in soup.find_all(True):

        for key, value in tag.attrs.items():

            if "gmp" in f"{key} {value}".lower():
                matches.append({
                    "tag": tag.name,
                    "attribute": key,
                    "value": str(value)[:250],
                })

    for match in matches[:15]:
        print(match)

    print("\n--- GMP RELATED SCRIPTS ---")

    for script in soup.find_all("script"):

        content = script.get_text()

        matches = list(re.finditer(
            r"gmp|grey.market|ajax|fetch\(",
            content,
            flags=re.IGNORECASE,
        ))

        for match in matches[:3]:

            start = max(0, match.start() - 100)
            end = match.end() + 150

            print(content[start:end])

    print("\n--- EXTERNAL SCRIPTS ---")

    for script in soup.find_all("script", src=True):
        print(script["src"])


if __name__ == "__main__":
    inspect_gmp_source()
