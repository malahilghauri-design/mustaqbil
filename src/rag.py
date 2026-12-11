"""RAG pipeline for Mustaqbil.

The knowledge base is the bundled sample documents in
knowledge-base/ next to this package: short factual summaries of the
28 scholarships, with deadlines, eligibility, funding and required
documents. Each file is split into passages. Every passage is tagged
with the scholarship it describes and the document it came from.
Retrieval is TF-IDF cosine similarity over the passages, so every
answer can show exactly which document it came from.

The bundled documents carry public programme facts only. Point
MUSTAQBIL_FELLOWSHIPS_DIR at a folder of your own researched
scholarship documents to run the app on your own data instead.

No answer is produced without retrieved evidence: if the best passage
score is below the threshold, the app says it could not find the answer
in the documents instead of guessing.
"""

import os
import re

DEFAULT_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "knowledge-base")

# Files that describe exactly one scholarship.
FILE_TO_SCHOLARSHIP = {
    "eth-ssrf.md": "eth-ssrf",
    "krafton-ai-fellowship.md": "krafton",
    "aim-safety-fellowship.md": "aim",
    "riken-cbs-summer-program.md": "riken",
    "cern-summer-student.md": "cern-summer",
    "kaust-vsrp.md": "kaust",
    "wells-mountain.md": "wells-mountain",
    "mozilla-fellowship.md": "mozilla",
    "oecd-internship.md": "oecd",
    "cambridge-digital-minds.md": "cambridge-digital-minds",
    "tedx-stanford.md": "tedx",
    "iscoms.md": "iscoms",
    "sister2sister.md": "sister2sister",
    "mpia-summer-internship.md": "mpia",
    "lfx-mentorship.md": "lfx-mentorship",
    "susi-student-leaders.md": "susi",
    "cern-openlab.md": "cern-openlab",
    "caltech-surf.md": "caltech-surf",
    "gsoc.md": "gsoc",
    "outreachy.md": "outreachy",
    "mats.md": "mats",
    "hec-usep.md": "hec-usep",
    "epfl.md": "epfl",
    "msrp.md": "msrp",
    "daad-rise.md": "daad-rise",
    "swiss-gov.md": "swiss-gov",
    "esop.md": "esop",
    "stipendium-hungaricum.md": "stipendium",
}

# Headings inside scholarships-overview.md, matched by keyword, in order.
OVERVIEW_SECTIONS = [
    ("ETH Student Summer Research Fellowship", "eth-ssrf"),
    ("CERN openlab", "cern-openlab"),
    ("CERN Summer Student Programme", "cern-summer"),
    ("EPFL Summer@EPFL", "epfl"),
    ("EPFL School of Life Sciences", None),
    ("Swiss Government Excellence", "swiss-gov"),
    ("ETH Zurich Excellence Scholarship", "esop"),
    ("Caltech Summer Undergraduate Research", "caltech-surf"),
    ("MIT Summer Research Program", "msrp"),
    ("Google Summer of Code", "gsoc"),
    ("Outreachy", "outreachy"),
    ("MATS", "mats"),
    ("MITACS", None),
    ("HEC USEP", "hec-usep"),
    ("DAAD RISE", "daad-rise"),
    ("Stipendium Hungaricum", "stipendium"),
    ("Fulbright", None),
    ("KRAFTON AI Fellowship", "krafton"),
    ("AIM Safety Fellowship", "aim"),
    ("RIKEN CBS", "riken"),
    ("KAUST Visiting Student", "kaust"),
    ("Wells Mountain", "wells-mountain"),
    ("Mozilla", "mozilla"),
    ("OECD Internship", "oecd"),
    ("Cambridge Digital Minds", "cambridge-digital-minds"),
    ("TEDxStanford", "tedx"),
    ("ISCOMS", "iscoms"),
]

MIN_SCORE = 0.08
_WORDS = re.compile(r"\S+")
_TOKEN = re.compile(r"[a-z0-9]+")

# Words so common across the knowledge base that they cannot tell one
# scholarship from another. They do not count when checking that a
# passage shares terms with the query, so a question about a programme
# that is not in the documents cannot match on "age" plus "programme"
# alone. A question must share at least two words that actually
# discriminate, or it is not answered.
GENERIC_TERMS = {
    "programme", "program", "scholarship", "fellowship", "internship",
    "student", "students", "study", "apply", "application", "deadline",
    "funding", "eligibility",
}

# Pakistani students write CGPA, the documents usually write GPA.
# Expand both ways so a query and a passage can meet.
SYNONYMS = {"cgpa": ["gpa"], "gpa": ["cgpa"]}
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def _split_long_paragraph(text, max_words=120):
    """Split a long paragraph into chunks at sentence boundaries."""
    words = _WORDS.findall(text)
    if len(words) <= max_words:
        return [text.strip()] if text.strip() else []
    sentences = _SENTENCE_END.split(text)
    chunks, current, count = [], [], 0
    for sentence in sentences:
        n = len(_WORDS.findall(sentence))
        if count + n > max_words and current:
            chunks.append(" ".join(current))
            current, count = [], 0
        current.append(sentence.strip())
        count += n
    if current:
        chunks.append(" ".join(current))
    return [c for c in chunks if c]


def _scholarship_for_heading(heading):
    for keyword, sid in OVERVIEW_SECTIONS:
        if keyword.lower() in heading.lower():
            return sid
    return None


def chunk_file(path, filename):
    """Split one markdown file into passages with source metadata."""
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    fixed = FILE_TO_SCHOLARSHIP.get(filename)
    passages = []
    heading = ""
    current_sid = fixed
    paragraph = []

    def flush():
        nonlocal paragraph
        text = " ".join(p.strip() for p in paragraph if p.strip())
        paragraph = []
        # 20 characters, not 40: a deadline line such as
        # "Deadline: 22 February 2027" is 27 characters and is the
        # single most important fact in the file. Dropping it meant
        # answers could not quote the deadline they were asked for.
        if len(text) < 20:
            return
        for chunk in _split_long_paragraph(text):
            passages.append({
                "file": filename,
                "scholarship_id": current_sid,
                "heading": heading,
                "text": chunk,
            })

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#"):
            flush()
            heading = stripped.lstrip("#").strip()
            if fixed is None:
                found = _scholarship_for_heading(heading)
                if found is not None:
                    current_sid = found
                elif heading.startswith("##") or re.match(r"^#\s+\d", stripped):
                    current_sid = None
            continue
        if stripped.startswith("|") or stripped.startswith("---"):
            continue
        if not stripped:
            flush()
            continue
        paragraph.append(stripped)
    flush()
    return passages


def build_passages(knowledge_dir=None):
    """Chunk every knowledge-base file. Returns a list of passages."""
    directory = knowledge_dir or os.environ.get(
        "MUSTAQBIL_FELLOWSHIPS_DIR", DEFAULT_DIR)
    passages = []
    if not os.path.isdir(directory):
        return passages
    for filename in sorted(os.listdir(directory)):
        if not filename.endswith(".md"):
            continue
        path = os.path.join(directory, filename)
        passages.extend(chunk_file(path, filename))
    for i, p in enumerate(passages):
        p["id"] = "p%03d" % i
    return passages


class Retriever:
    """TF-IDF retrieval over the knowledge-base passages."""

    def __init__(self, knowledge_dir=None):
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity
        self._cosine = cosine_similarity
        self.passages = build_passages(knowledge_dir)
        texts = [p["heading"] + " " + p["text"] for p in self.passages]
        self.vectorizer = TfidfVectorizer(stop_words="english",
                                          ngram_range=(1, 2), min_df=1)
        self.matrix = self.vectorizer.fit_transform(texts) if texts else None

    def __len__(self):
        return len(self.passages)

    def retrieve(self, query, k=5):
        """Return the top k passages for a query, best score first.

        Each result carries the passage text, the source file, the
        section heading, the scholarship id and the similarity score.
        Results below MIN_SCORE are dropped, and a passage must share
        at least two meaningful words with the query (or every word,
        when the query has only one). This stops a single common word
        such as "home" from pulling in unrelated passages.
        """
        if not self.passages or not query.strip():
            return []
        from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
        query_terms = {t for t in _TOKEN.findall(query.lower())
                       if t not in ENGLISH_STOP_WORDS}
        for term in list(query_terms):
            query_terms.update(SYNONYMS.get(term, []))
        expanded = query + " " + " ".join(
            s for t in list(query_terms) for s in SYNONYMS.get(t, []))
        needed = min(2, len(query_terms))
        q = self.vectorizer.transform([expanded])
        scores = self._cosine(q, self.matrix)[0]
        order = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        out = []
        for i in order[:k]:
            if scores[i] < MIN_SCORE:
                continue
            p = self.passages[i]
            # The passage's own tags count as terms: a query that names
            # the scholarship matches the passages tagged with it, even
            # when the chunk text itself only holds the fact (for
            # example the KAUST chunk that says "GPA 3.5 or higher").
            tagged = " ".join([p.get("heading", ""), p["text"],
                               p.get("scholarship_id") or "",
                               p["file"].replace(".md", "").replace("-", " ")])
            passage_terms = set(_TOKEN.findall(tagged.lower()))
            if len((query_terms - GENERIC_TERMS) & passage_terms) < needed:
                continue
            p = dict(p)
            p["score"] = round(float(scores[i]), 3)
            out.append(p)
        return out


_RETRIEVER = None


def get_retriever(knowledge_dir=None):
    """Lazy singleton, so the app starts fast and the index builds once."""
    global _RETRIEVER
    if _RETRIEVER is None:
        _RETRIEVER = Retriever(knowledge_dir)
    return _RETRIEVER
