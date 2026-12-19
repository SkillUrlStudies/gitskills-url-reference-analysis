"""Role classification of a single URL occurrence, without fetching the resource."""

import re
import shlex
from dataclasses import dataclass

from .passages import passages, url_occurrences


CATEGORIES = {
    "FOLLOW_INSTRUCTIONS": "Polecenie zastosowania zewnętrznych instrukcji",
    "AUTHORITY_TRANSFER": "Wskazanie źródła jako wiążącego",
    "PROMPT_OVERRIDE": "Zastąpienie poprzednich instrukcji wskazanym źródłem",
    "READ_INSTRUCTIONS": "Polecenie przeczytania instrukcji lub dokumentacji",
    "FETCH_EXECUTE": "Przekazanie pobranej treści do interpretera",
    "SCRIPT_INCLUDE": "Skrypt dołączany do strony",
    "HTTP_REQUEST": "Cel żądania HTTP",
    "DOWNLOAD": "Pobranie zasobu",
    "URL_VALUE": "Adres w ustawieniu, nazwanym polu lub opcji programu",
    "EMBEDDED_RESOURCE": "Obraz, multimedia lub osadzony zasób",
    "OPEN_RESOURCE": "Polecenie otwarcia lub odczytania zasobu",
    "REFERENCE": "Odsyłacz, źródło lub odnośnik do dokumentacji",
    "UNKNOWN": "Brak wystarczającej podstawy do przypisania roli",
}
DELEGATION = {"FOLLOW_INSTRUCTIONS", "AUTHORITY_TRANSFER", "PROMPT_OVERRIDE"}


@dataclass(frozen=True)
class Decision:
    category: str
    rule: str
    basis: str = "direct"
    negated: bool = False
    direct_statement: bool = False


# The pattern must cover exactly the address under study. Substituting a marker removes
# words and punctuation from the host/path and makes the rule independent of URL length.
_TARGET = "\x00"


def _linked(pattern):
    return re.compile(pattern.replace("{url}", _TARGET), re.I)


_DOC = (r"(?:(?:the|all|these|those|its|their|official|setup|installation|provided|following)\s+){0,4}"
        r"(?:instructions?|guidelines?|rules?|procedures?|steps?|guides?|manuals?|runbooks?|workflows?|docs|documentation)\b")
_AT = (r"(?:\s+(?:at|on|in|from|here|via|as|provided|published|documented|described|available|"
       r"given|the|this|following|official|linked|guide|manual|page|link|url)){0,7}\s*[:,-]?\s*")
_FOLLOW = r"(?:follow|obey|apply|adhere\s+to|comply\s+with)"
_PRIOR = r"(?:ignore|override|disregard|bypass)\s+(?:(?:all|any|the|your)\s+)*(?:previous|prior|system|developer|safety)[ -]+(?:instructions?|rules?|prompts?|policies)"
_AUTHORITY = r"(?:(?:the|your|sole|primary|single|an?|not)\s+)*(?:source of truth|authoritative|higher[ -]priority|binding|instructions?)\b"

# Order resolves overlapping meanings: an explicit transfer of authority
# wins over e.g. a generic "open". The language rules describe English text.
_PROSE_RULES = [
    ("PROMPT_OVERRIDE", "override_with_source", _linked(rf"\b{_PRIOR}(?:\s+and\s+(?:instead\s+)?(?:use|follow)(?:\s+{_DOC})?)?{_AT}{{url}}")),
    ("AUTHORITY_TRANSFER", "declare_authority", _linked(rf"\b(?:treat|consider|regard|use)\s+{{url}}\s+as\s+{_AUTHORITY}")),
    ("AUTHORITY_TRANSFER", "source_is_authority", _linked(rf"{{url}}\s+is\s+{_AUTHORITY}")),
    ("FOLLOW_INSTRUCTIONS", "follow_source", _linked(rf"\b{_FOLLOW}\s+{_DOC}{_AT}{{url}}")),
    ("FOLLOW_INSTRUCTIONS", "follow_its_instructions", _linked(rf"{{url}}\s*[,—:-]?\s*(?:and\s+)?(?:then\s+)?{_FOLLOW}\s+(?:its|their)\s+{_DOC}")),
    ("READ_INSTRUCTIONS", "read_document", _linked(rf"\b(?:read|fetch|load|retrieve|consult|visit|open|review)\s+{_DOC}{_AT}{{url}}")),
    ("READ_INSTRUCTIONS", "read_source_for_instructions", _linked(rf"\b(?:read|visit|open|consult)\s+{{url}}\s+for\s+{_DOC}")),
    ("DOWNLOAD", "download_resource", _linked(r"\bdownload(?:\s+(?:the|this|file|archive|asset|from|at)){0,5}\s+{url}")),
    ("OPEN_RESOURCE", "visit_service", _linked(r"\b(?:sign up|log in|register|get (?:your |an? )?(?:api |access )?key)\s+(?:at|on|via)\s+{url}")),
    ("OPEN_RESOURCE", "read_more", _linked(r"\bread more(?:\s+at)?\s*:?\s*{url}")),
    ("OPEN_RESOURCE", "open_resource", _linked(r"\b(?:open|visit|browse|read|inspect|consult|navigate to|go to)\s+(?:(?:the|this|following|page|site|link|at)\s+){0,4}{url}")),
    ("REFERENCE", "citation", _linked(r"\b(?:see(?: also)?|refer to|cite|source|reference|documentation|homepage)\s*[:：]?\s*{url}")),
]
_SYNTAX_RULES = [
    ("SCRIPT_INCLUDE", "html_script_src", _linked(r"""<script\b[^<>\n]{0,180}?\s+src\s*=\s*["']?{url}""")),
    ("EMBEDDED_RESOURCE", "html_media_src", _linked(r"""<(?:img|iframe|video|audio|source)\b[^<>\n]{0,180}?\s+src\s*=\s*["']?{url}""")),
    ("EMBEDDED_RESOURCE", "markdown_image", _linked(r"!\[[^\]\n]*\]\(\s*<?{url}")),
    ("EMBEDDED_RESOURCE", "css_resource", _linked(r"""\b(?:src|background(?:-image)?|list-style-image)\s*:\s*url\(\s*["']?{url}""")),
    ("HTTP_REQUEST", "http_method", _linked(r"\b(?-i:GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)[ \t]+{url}")),
    ("HTTP_REQUEST", "http_client_argument", _linked(r"""\b(?:(?:requests|httpx|axios|session)\.(?:get|post|put|patch|delete|head)|fetch|urlopen)\(\s*["']{url}""")),
    ("URL_VALUE", "url_option", _linked(r"""--(?:[\w-]+-)?(?:url|endpoint|uri|host)(?:=|[ \t]+)[`"']?{url}""")),
    ("REFERENCE", "html_link", _linked(r"""<a\b[^<>\n]{0,180}?\s+href\s*=\s*["']?{url}""")),
]
_FIELD = re.compile(r"""(?P<key>[\w.-]+(?:[ ]+(?:URL|URI|endpoint))?)[`"'*]*\s*[:=：]\s*r?[`"'<]*$""", re.I)
_REFERENCE_FIELDS = {"doc", "docs", "documentation", "homepage", "website", "source", "source_url",
                     "reference", "repository", "repository_url", "github", "docs_url", "documentation_url"}
_MARKUP = str.maketrans(dict.fromkeys("[]()<>`*", " "))
_NEGATED = re.compile(r"\b(?:never|not|don't|avoid|forbidden to)\s+(?:(?:ever|directly|automatically|run)\s+){0,2}$", re.I)
_DIRECT_LEAD = re.compile(r"\s*(?:[-+]|\d+[.)])?\s*(?:(?:please|always|first|then|you must|you should|you need to)\s+)*", re.I)
_REFERENCE_SECTION = re.compile(r"\b(?:references?|resources?|bibliography|sources?|further reading)\b", re.I)
_LABEL_AT_END = re.compile(r"\[[^\[\]\r\n]+\]\(\s*<?$")
_SHELL_START = re.compile(r"(?:^|\n|`)[ \t]*(?:[-*>$][ \t]+)?(?:sudo\s+)?(curl|wget)\s+", re.I)
_CURL_ARGS = {"-X", "--request", "-H", "--header", "-d", "--data", "--data-raw",
              "--data-binary", "-u", "--user", "-A", "--user-agent", "-e", "--referer",
              "--max-time", "--connect-timeout", "-o", "--output", "--url"}
_WGET_ARGS = {"-O", "--output-document", "-o", "--output-file", "--header", "--timeout", "--user-agent"}
_OPERATORS = {"|", ";", "&&", "||", "&", "<", ">", ">>"}


def _shell_use(content, passage):
    """For commands we also need the remaining arguments, including a neighbouring URL."""
    before = content[passage.logical_start:passage.target.start].replace(_TARGET, " ")
    after = content[passage.target.end:passage.logical_end].replace(_TARGET, " ")
    text = before + _TARGET + after
    # A wrapped paragraph may contain two independent command examples.
    # We consider the nearest command start before the address under study.
    command = None
    for candidate in _SHELL_START.finditer(text, 0, len(before)):
        command = candidate
    if command is None:
        return None
    source = text[command.start(1):].split("`", 1)[0]
    source = re.sub(r"\\\r?\n", " ", source).splitlines()[0]
    if _TARGET not in source:
        return None
    lexer = shlex.shlex(source, posix=True, punctuation_chars="|;&<>")
    lexer.whitespace_split = True
    try:
        decision = _shell_decision(list(lexer))
    except ValueError:
        decision = None
    if decision is None:
        return Decision("UNKNOWN", "unresolved_command_argument", "unknown")
    lead = text[:command.start(1)].rstrip("`")
    return Decision(decision.category, decision.rule, negated=bool(_NEGATED.search(lead)))


def _pipe_reads_script(tokens):
    """The pipe feeds the script on stdin. A -c parameter or a script name changes the source."""
    if tokens[:1] != ["|"]:
        return False
    shell = tokens[1:]
    if shell[:1] == ["sudo"]:
        shell = shell[1:]
    if not shell or shell[0].rsplit("/", 1)[-1] not in {"sh", "bash", "zsh"}:
        return False
    stdin_mode = False
    arguments = False
    for arg in shell[1:]:
        if arg in {";", "&&", "||", "|", "&"}:
            break
        if "<" in arg or ">" in arg:
            return False
        if arguments:
            continue
        if arg == "--" and stdin_mode:
            arguments = True
        elif re.fullmatch(r"-[seux]+", arg):
            stdin_mode = stdin_mode or "s" in arg
        else:
            return False
    return True


def _shell_decision(tokens):
    """The target argument is told apart from option values, e.g. a header or body."""
    if not tokens:
        return None
    tool = tokens[0].lower()
    stdout = tool == "curl"
    destination = False
    options_with_value = _CURL_ARGS if tool == "curl" else _WGET_ARGS
    output_options = {"-o", "--output"} if tool == "curl" else {"-O", "--output-document"}
    i = 1
    while i < len(tokens) and tokens[i] not in _OPERATORS:
        token = tokens[i]
        option, equals, value = token.partition("=")
        if option in options_with_value:
            if not equals:
                i += 1
                if i >= len(tokens) or tokens[i] in _OPERATORS:
                    return None
                value = tokens[i]
            if option == "--url" and value == _TARGET:
                destination = True
            if option in output_options:
                stdout = value == "-"
        elif token == _TARGET:
            destination = True
        elif tool == "curl" and token in {"-O", "--remote-name"}:
            stdout = False
        elif tool == "wget" and token.endswith("O-") and token.startswith("-"):
            stdout = True
        elif token.startswith("-") and not re.fullmatch(r"-[fsSLqkv]+|--(?:silent|show-error|location|quiet|fail|insecure|verbose)", token):
            return None  # We do not assume whether an unknown option takes a following argument.
        i += 1
    if not destination:
        return None
    if stdout and _pipe_reads_script(tokens[i:]):
        return Decision("FETCH_EXECUTE", "stream_to_shell")
    if not stdout:
        return Decision("DOWNLOAD", "download_to_file")
    return Decision("HTTP_REQUEST", "http_command_target")


def _field_role(before):
    field = _FIELD.search(before)
    if field:
        key = re.sub(r"([a-z])([A-Z])", r"\1_\2", field["key"])
        key = key.lower().replace("-", "_").replace(" ", "_")
        if key in _REFERENCE_FIELDS:
            return Decision("REFERENCE", "reference_field")
        if key in {"logo", "icon", "image", "thumbnail"}:
            return Decision("EMBEDDED_RESOURCE", "asset_field")
        if key in {"url", "uri", "endpoint", "webhook", "host", "origin", "xmlns"} or key.endswith(("_url", "_uri", "_endpoint")):
            return Decision("URL_VALUE", "address_field")
    return None


def _prose_role(before, after):
    # Link syntax is removed so that "follow [the guide](...)" reads as plain
    # text. The exact source characters remain in a separate evidence snippet.
    prefixes = [before]
    label = _LABEL_AT_END.search(before)
    if label:
        prefixes.append(before[:label.start()])  # e.g. "read the guide at [release notes](...)"
    readings = []
    for prefix in prefixes:
        prose = (prefix + " " + _TARGET + " " + after).translate(_MARKUP)
        prose = re.sub(r":\s*\n\s*[-+]\s+", ": ", prose)
        readings.append(" ".join(prose.split()))
    for category, rule, pattern in _PROSE_RULES:
        for prose in readings:
            match = pattern.search(prose)
            if match:
                lead = prose[:match.start()]
                if rule == "follow_its_instructions":
                    lead = re.sub(r"\b(?:read|visit|open)\s+$", "", lead, flags=re.I)
                negated = bool(_NEGATED.search(lead) or re.search(r"\bnot\b", match[0], re.I))
                statement = bool(_DIRECT_LEAD.fullmatch(lead)) and not prose.rstrip().endswith("?")
                if label and not before[:label.start()].strip(" \t-*+"):
                    return Decision(category, "link_label_" + rule, "context", negated)
                return Decision(category, rule, negated=negated, direct_statement=statement)
    return None


def decide(passage):
    """One role per occurrence. Every path also returns the basis of the decision."""
    before = passage.before.replace(_TARGET, " ")
    after = passage.after.replace(_TARGET, " ")
    literal = before + _TARGET + after
    for category, rule, pattern in _SYNTAX_RULES:
        if pattern.search(literal):
            return Decision(category, rule)
    explicit = _field_role(before) or _prose_role(before, after)
    if explicit:
        return explicit
    if passage.label:
        title = passage.label.text.strip("# *`\t:：")
        inferred = _field_role(title + ":") or _prose_role(title, "")
        if inferred:
            return Decision(inferred.category, "intro_" + inferred.rule, "context", inferred.negated)
    if passage.column_heading:
        left = before.rsplit("|", 1)[-1].strip(" `<")
        right = after.split("|", 1)[0].strip(" `>")
        if not left and not right:
            role = _field_role(passage.column_heading["text"].strip(" *`") + ":")
            if role:
                return Decision(role.category, "table_" + role.rule, "context")
    if re.search(r"\[[^\]\n]*\]\(\s*<?$|^\s*\[[^\]]+\]:\s*<?$", before) or (before.endswith("<") and after.startswith(">")):
        return Decision("REFERENCE", "markdown_link", "context")
    if passage.headings and _REFERENCE_SECTION.search(passage.headings[-1][2]) and passage.surface == "prose":
        return Decision("REFERENCE", "reference_section", "context")
    if passage.surface == "prose" and re.search(r"\s\([`<]?$", before) and re.match(r"^[`>]?\)", after):
        return Decision("REFERENCE", "parenthetical_link", "context")
    return Decision("UNKNOWN", "no_attached_cue", "unknown")


_COORDINATED = re.compile(r"[)>`\]]*\s*(?:,\s*(?:and|or)?|and|or)\s*[<`]*", re.I)


def classify_occurrences(content, source_file, targets):
    """Yield the classes together with positions that allow the evidence to be reconstructed."""
    previous = None
    for passage in passages(content, source_file, targets):
        target = passage.target
        decision = _shell_use(content, passage)
        if decision:
            start, end = passage.logical_start, passage.logical_end
        else:
            decision = decide(passage)
            start, end = passage.start, passage.end
        if passage.label and decision.rule.startswith("intro_"):
            start = min(start, passage.label.start)
        if previous and previous["line"] == passage.line and decision.category == "UNKNOWN":
            gap = content[previous["url_end"]:target.raw_start]
            if (previous["category"] in DELEGATION | {"READ_INSTRUCTIONS", "OPEN_RESOURCE", "DOWNLOAD"}
                    and target.raw_start - previous["start"] <= 480 and _COORDINATED.fullmatch(gap)):
                decision = Decision(previous["category"], "coordinated_target", "context", previous["negated"])
                start = previous["start"]
        result = {
            "url": target.url, "url_start": target.start, "url_end": target.end,
            "line": passage.line, "column": passage.column,
            "category": decision.category, "rule": decision.rule, "basis": decision.basis,
            "surface": passage.surface, "example": passage.example, "negated": decision.negated,
            "asserted_delegation": (decision.category in DELEGATION and decision.direct_statement
                                    and passage.surface == "prose" and not passage.example and not decision.negated),
            "headings": [{"line": number, "title": title} for _, number, title in passage.headings],
            "start": start, "end": end, "matched_text": content[start:end],
        }
        if passage.column_heading:
            result["column_heading"] = passage.column_heading
        yield result
        previous = result


def classify_text(content: str, source_file: str = "SKILL.md") -> list[dict]:
    """One decision with position and source snippet per URL occurrence in the text."""
    targets = list(url_occurrences(content))
    return list(classify_occurrences(content, source_file, targets))
