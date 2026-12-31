"""spaCy resume analyzer: no LLM. Same output shape as analyzer.analyze()."""
import re
from functools import lru_cache

import spacy
from spacy.matcher import PhraseMatcher
from spacy.util import filter_spans

from .analyzer import (Job, Project, Requirements, Resume, Skill, canon,
                       extract_text, score)

# canonical name -> spellings. Extend this list for your target roles.
SKILLS = {s: [s] for s in [
    "Python", "Java", "C++", "C#", "TypeScript", "SQL", "Django", "Flask", "FastAPI",
    "Spring Boot", "Angular", "Vue", "HTML", "CSS", "Tailwind", "MySQL", "MongoDB",
    "Redis", "Docker", "AWS", "Azure", "GCP", "Git", "Linux", "Kafka", "GraphQL",
    "TensorFlow", "PyTorch", "Pandas", "NumPy", "System Design", "Machine Learning"]}
SKILLS.update({
    "JavaScript": ["JavaScript", "JS"], "React": ["React", "React.js", "ReactJS"],
    "Node.js": ["Node.js", "NodeJS"], "PostgreSQL": ["PostgreSQL", "Postgres"],
    "Kubernetes": ["Kubernetes", "K8s"], "Go": ["Golang"],
    "Django REST Framework": ["Django REST Framework", "DRF"],
    "REST API": ["REST API", "REST APIs", "RESTful APIs"],
    "Data Structures and Algorithms": ["Data Structures and Algorithms", "DSA"]})

HEADINGS = {"experience": r"(work |professional )?experience|employment( history)?|internships?",
            "projects": r"(key |personal |academic )?projects",
            "education": r"education|academics?",
            "other": r"(technical )?skills|summary|profile|certifications|achievements|languages"}
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
DATE = r"(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{4}|\d{1,2}/\d{4}|\d{4}-\d{2})"
RANGE = re.compile(rf"({DATE})\s*(?:-|–|—|to)\s*({DATE}|present|current)", re.I)

@lru_cache(maxsize=1)
def pipeline():
    nlp = spacy.load("en_core_web_sm")
    matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
    for name, forms in SKILLS.items():
        matcher.add(name, [nlp.make_doc(f) for f in forms])
    return nlp, matcher

def clean_lines(text):
    return [c for line in text.splitlines()
            if (c := re.sub(r"[*_`]|^\s*#+\s*", "", line).strip())]

def find_skills(lines):
    """Return {skill: first line that shows it}."""
    nlp, matcher = pipeline()
    found = {}
    for line in lines:
        doc = nlp.make_doc(line.replace("/", " / "))
        for span in filter_spans(matcher(doc, as_spans=True)):   # longest match wins
            found.setdefault(span.label_, line)
    return found

def sections(lines):
    out, current = {k: [] for k in HEADINGS}, "other"
    for line in lines:
        head = line.strip(" :|-").lower()
        match = next((k for k, p in HEADINGS.items() if re.fullmatch(p, head)), None)
        if match:
            current = match
        else:
            out[current].append(line)
    return out

def to_month(value):
    v = value.lower()
    if v in ("present", "current"):
        return "present"
    if m := re.fullmatch(r"(\d{4})-(\d{2})", v):
        return v
    if m := re.fullmatch(r"(\d{1,2})/(\d{4})", v):
        return f"{m[2]}-{int(m[1]):02d}"
    return f"{v[-4:]}-{MONTHS.index(v[:3]) + 1:02d}"

def parse_jobs(lines):
    nlp, _ = pipeline()
    jobs, previous = [], ""
    for line in lines:
        bullet = re.match(r"^[-•▪●]\s*(.+)", line)
        if m := RANGE.search(line):
            header = line[:m.start()].strip(" |,()-–—") or previous
            title, *rest = re.split(r"\s*[|,@]\s*|\s+at\s+", header)
            company = rest[0] if rest else next(
                (e.text for e in nlp(header).ents if e.label_ == "ORG"), "")
            jobs.append(Job(title=title, company=company,
                            start=to_month(m[1]), end=to_month(m[2])))
        elif bullet and jobs:
            jobs[-1].bullets.append(bullet[1])
        if not bullet:
            previous = line
    return jobs

def parse_requirements(jd):
    required, preferred, optional = [], [], False
    for line in clean_lines(jd):
        low = line.lower()
        flagged = bool(re.search(r"preferred|nice to have|good to have|bonus|a plus", low))
        if len(low) < 40 and (flagged or re.search(r"required|requirements|must have", low)):
            optional = flagged                       # a short line acts as a heading
        target = preferred if flagged or optional else required
        target += [s for s in find_skills([line]) if s not in target]
    years = re.search(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years|yrs)", jd, re.I)
    return Requirements(required_skills=required,
                        preferred_skills=[p for p in preferred if p not in required],
                        min_years=float(years[1]) if years else 0)

def analyze(data: bytes, filename: str, job_description: str) -> dict:
    lines = clean_lines(extract_text(data, filename))
    parts = sections(lines)
    skills = [Skill(name=n, evidence=e) for n, e in find_skills(lines).items()]
    projects = [Project(name=re.sub(r"^[-•▪●]\s*", "", l), technologies=list(find_skills([l])))
                for l in parts["projects"]]
    resume = Resume(skills=skills, jobs=parse_jobs(parts["experience"]),
                    projects=projects, education=parts["education"])
    report = score(resume, skills, parse_requirements(job_description), semantic=False)
    report.update(resume.model_dump())
    report["interview_focus"] = (
        [f"Depth check: {s}" for s in report["matched_skills"][:3]]
        + [f"Gap: {s}" for s in report["missing_skills"][:3]])
    return report
