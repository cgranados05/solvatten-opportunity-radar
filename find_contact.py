"""Find how to write to an organisation: a general address, or at least its contact page.

It reads only the official website. It keeps addresses of offices and teams, never of people,
and it does not try to read addresses that a website hides from programs."""
import re
from urllib.parse import urljoin, urlparse

import requests

from research_agent import HEADERS, clean, site

# Words of general mailboxes. An address without them could belong to a person: we ignore it.
GENERAL = ["info", "contact", "office", "hello", "hola", "enquir", "inquir", "comunica",
           "communic", "secretar", "admin", "general", "partner", "wash"]
CONTACT = r"(?i)conta[ck]t"
GUESSES = ["contact-us", "en/contact-us", "contact"]   # usual addresses of the contact page


def open_page(url):
    """Return the final address and the HTML of a page, or two empty texts."""
    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        response.raise_for_status()
        return response.url, response.text
    except requests.RequestException:
        return "", ""


def contact_links(url, html):
    """Return the links of a page that go to a contact page of the same website."""
    links = []
    for href, label in re.findall(r'(?s)<a[^>]+href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', html):
        link = urljoin(url, href)
        if site(link) == site(url) and re.search(CONTACT, href + clean(label)):
            links.append(link)
    return links


def general_address(html, name, country, website):
    """Return the first address of an office or a team in the page."""
    initials = "".join(word[0] for word in name.split()).lower()
    words = [*GENERAL, country.lower()] + ([initials] if len(initials) > 2 else [])
    for address in re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", html):
        mailbox, domain = address.lower().split("@")
        if site(website).endswith(domain) and any(word in mailbox for word in words):
            return address
    return ""


def find_contact(name, country, website):
    """Look in the page of the country first, and then in the main page of the website."""
    start = "{0.scheme}://{0.netloc}/".format(urlparse(website))
    contact_page = ""
    for first_page, guesses in ((website, GUESSES), (start, [])):
        url, html = open_page(first_page)
        links = contact_links(url, html)[:2]
        links += [urljoin(website.rstrip("/") + "/", guess) for guess in guesses]
        for number, link in enumerate([first_page, *links]):
            if number > 0:
                if contact_page:
                    break  # one contact page is enough
                url, html = open_page(link)
                if not re.search(CONTACT, url):
                    continue  # it does not exist, or it sent us to another page
                contact_page = url
            if address := general_address(html, name, country, website):
                return {"email": address, "page": url}
        if contact_page:
            break
    return {"email": "", "page": contact_page or website}


if __name__ == "__main__":
    from research_agent import read_described
    for row in read_described().values():
        print(row["name"], "-", row["country"], find_contact(row["name"], row["country"], row["website"]))
