"""Shared URL recognition for the graph and the v2 statistics.

In the text we look for http://, https://, www. and //host.
Bare names such as example.com are not searched for, as they are easily confused with files.
A URL keeps its spelling, scheme, query parameters and # fragment. Only the surrounding
text/Markdown characters are cleaned off. No addresses are fetched from the network.
"""

import re
from ipaddress import ip_address
from urllib.parse import urlsplit


# The regex picks candidates; get_domain then checks the host and port.
URL_PATTERN = r"""(?i)(?:https?://|www\.|//)[^\s<>"'`]+"""
URL_RE = re.compile(URL_PATTERN)

# Each hostname label: 1-63 characters, no leading or trailing hyphen.
HOST_LABEL_RE = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", re.I)

# The SQL also keeps one character before the candidate. This lets the later
# extract_urls recognise e.g. @www. in an e-mail or :// in ftp:// and reject them.
# It is the same pattern with an optional context character, also valid in DuckDB.
URL_CONTEXT_PATTERN = "(?i).?" + URL_PATTERN.removeprefix("(?i)")


def clean_url(url, *, legacy=False):
    """Strip trailing punctuation and unbalanced brackets, but not those of the address."""
    url = url.strip()
    # If the URL comes from Markdown and the link text is also a URL,
    # pick the actual target address from the parentheses.
    # Explicit historical reconstruction. The archived index predates this split.
    if not legacy and "](" in url:
        url = url.split("](", 1)[1]

    opening_brackets = {")": "(", "]": "[", "}": "{"}

    while url:
        last = url[-1]
        if last in ".,;:!?`*":
            url = url[:-1]
        elif last in opening_brackets and url.count(last) > url.count(opening_brackets[last]):
            url = url[:-1]
        else:
            break

    return url


def is_valid_hostname(domain):
    """Check hostname or IP syntax, without DNS or a public-suffix list."""
    if not domain or "%" in domain:
        return False

    try:
        ip_address(domain)
        return True
    except ValueError:
        pass

    # A malformed IPv4 (e.g. 999.1.2.3) is not accepted as a domain name.
    if all(part.isdigit() for part in domain.split(".")):
        return False

    try:
        # Internationalised names are checked in their ASCII (IDNA) form.
        # This does not alter the spelling of the returned URL or domain.
        ascii_domain = domain.encode("idna").decode("ascii")
    except UnicodeError:
        return False

    if len(ascii_domain) > 253:
        return False
    return all(HOST_LABEL_RE.fullmatch(label) for label in ascii_domain.split("."))


def get_domain(url):
    """Read the hostname, also from www.example.com and example.com/path.

    For an address without a scheme, // is prepended only for parsing.
    The result omits the port and credentials, is lower-case and has no trailing
    dot. Subdomains stay separate; localhost and IPs are counted as well.
    Host syntax and port number are checked, without DNS or full URL validation.
    """
    if not url:
        return None

    value = url.strip()
    if not value or any(char.isspace() for char in value):
        return None

    has_protocol = re.match(r"^[a-z][a-z0-9+.-]*://", value, re.I)
    if not has_protocol and not value.startswith("//"):
        value = "//" + value

    try:
        parsed = urlsplit(value)
        domain = parsed.hostname
        # Reading the port raises ValueError for letters or out-of-range values.
        _ = parsed.port
    except ValueError:
        return None

    if not domain:
        return None

    domain = domain.lower().removesuffix(".")
    if not is_valid_hostname(domain):
        return None

    return domain


def iter_url_matches(content, *, legacy=False):
    """Yield the match in the text and the cleaned URL, if it has a host."""
    for match in URL_RE.finditer(content):
        raw = match.group(0)
        previous = content[match.start() - 1] if match.start() else ""

        # Do not cut www. out of the middle of an e-mail/path, nor // out of ftp://.
        if previous and (previous.isalnum() or previous in "_@./-"):
            continue
        if raw.startswith("//") and previous == ":":
            continue

        url = clean_url(raw, legacy=legacy)
        domain = get_domain(url)
        if domain is None:
            continue

        # A bare //todo may be a code comment. For addresses without a
        # scheme we require a dotted name, an IPv6 address or localhost.
        # Check the original prefix: clean_url may turn www.) into www.
        if raw.lower().startswith(("www.", "//")):
            if "." not in domain and ":" not in domain and domain != "localhost":
                continue

        yield match, url


def extract_urls(content, *, legacy=False):
    """List of distinct URLs in order of first occurrence in the file."""
    return list(dict.fromkeys(url for match, url in iter_url_matches(content, legacy=legacy)))


def remove_urls(content, *, legacy=False):
    """Mask URLs so that their paths are not taken for local files."""
    parts = []
    end = 0
    for match, url in iter_url_matches(content, legacy=legacy):
        parts.append(content[end:match.start()])
        parts.append(" ")
        end = match.end()
    parts.append(content[end:])
    return "".join(parts)
