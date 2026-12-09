import re


NOT_DETECTED = "Not detected"

EMAIL_PATTERN = re.compile(
    r"(?<![\w.-])[A-Z0-9.!#$%&'*+/=?^_`{|}~-]+"
    r"@[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?"
    r"(?:\.[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?)+",
    re.IGNORECASE,
)
PHONE_PATTERN = re.compile(r"(?<!\w)\+?\d[\d\s().-]{8,}\d(?!\w)")
NAME_PATTERN = re.compile(
    r"^\s*(?:candidate\s+name|name)\s*[:\-]\s*"
    r"([A-Za-z][A-Za-z .'-]{1,79})\s*$",
    re.IGNORECASE | re.MULTILINE,
)
DEGREE_PATTERNS = (
    (r"\bBachelor\s+of\s+Technology\b", "B.Tech"),
    (r"\bBachelor\s+of\s+Engineering\b", "B.E."),
    (r"\bMaster\s+of\s+Technology\b", "M.Tech"),
    (r"\bMaster\s+of\s+Engineering\b", "M.E."),
    (r"\bBachelor\s+of\s+Science\b", "B.Sc"),
    (r"\bMaster\s+of\s+Science\b", "M.Sc"),
    (r"\bBachelor\s+of\s+Computer\s+Applications\b", "BCA"),
    (r"\bMaster\s+of\s+Computer\s+Applications\b", "MCA"),
    (r"\bB\.?\s*Tech\.?\b", "B.Tech"),
    (r"\bM\.?\s*Tech\.?\b", "M.Tech"),
    (r"\bB\.?\s*E\.?\b", "B.E."),
    (r"\bM\.?\s*E\.?\b", "M.E."),
    (r"\bB\.?\s*Sc\.?\b", "B.Sc"),
    (r"\bM\.?\s*Sc\.?\b", "M.Sc"),
    (r"\bBCA\b", "BCA"),
    (r"\bMCA\b", "MCA"),
    (r"\bDiploma\b", "Diploma"),
    (r"\b(?:12th|HSC)\b", "12th / HSC"),
    (r"\b(?:10th|SSC)\b", "10th / SSC"),
)
EDUCATION_LABEL_PATTERN = re.compile(
    r"^\s*(?:degree|qualification)\s*[:\-]\s*(.+?)\s*$",
    re.IGNORECASE | re.MULTILINE,
)
INSTITUTION_LABEL_PATTERN = re.compile(
    r"^\s*(?:college|university|institute|institution|school)"
    r"\s*[:\-]\s*(.+?)\s*$",
    re.IGNORECASE | re.MULTILINE,
)
INSTITUTION_LINE_PATTERN = re.compile(
    r"^\s*(.{2,120}?\b(?:university|college|institute|institution|school)\b.*?)\s*$",
    re.IGNORECASE | re.MULTILINE,
)
FIELD_LABEL_PATTERN = re.compile(
    r"^\s*(?:field|specialization|specialisation|major|branch)"
    r"\s*[:\-]\s*(.+?)\s*$",
    re.IGNORECASE | re.MULTILINE,
)
GRADUATION_YEAR_LABEL_PATTERN = re.compile(
    r"(?:graduation|graduated|passing|passed)\s*(?:year|out)?\s*[:\-]?\s*"
    r"((?:19|20)\d{2})",
    re.IGNORECASE,
)
YEAR_PATTERN = re.compile(r"\b((?:19|20)\d{2})\b")
DEGREE_CONTEXT_PATTERN = re.compile(
    r"^.*(?:" + "|".join(pattern for pattern, _ in DEGREE_PATTERNS) + r").*$",
    re.IGNORECASE | re.MULTILINE,
)
EXPERIENCE_SECTION_PATTERN = re.compile(
    r"^(?:(?:professional|work)\s+)?experience\s*$|^internships?\s*$",
    re.IGNORECASE,
)
END_SECTION_PATTERN = re.compile(
    r"^(?:education|skills?|projects?|certifications?|achievements?|"
    r"publications?|summary|profile|contact|references?)\s*:?[\s-]*$",
    re.IGNORECASE,
)
ROLE_PATTERN = re.compile(
    r"\b(?:software\s+development\s+engineer|software\s+engineer|"
    r"machine\s+learning\s+engineer|ml\s+engineer|ai\s+engineer|"
    r"data\s+scientist|data\s+analyst|full[- ]stack\s+developer|"
    r"frontend\s+developer|backend\s+developer|web\s+developer|"
    r"devops\s+engineer|research\s+assistant|developer|engineer|"
    r"scientist|analyst|internship|intern)\b",
    re.IGNORECASE,
)
COMPANY_LABEL_PATTERN = re.compile(
    r"^\s*(?:company|organization|organisation|employer)\s*[:\-]\s*(.+?)\s*$",
    re.IGNORECASE,
)
DURATION_PATTERN = re.compile(
    r"(?P<duration>(?:(?:[A-Za-z]{3,9}\s+)?(?:\d{1,2}[/-])?"
    r"(?:19|20)\d{2}\s*(?:[-–—]|to)\s*"
    r"(?:(?:[A-Za-z]{3,9}\s+)?(?:\d{1,2}[/-])?"
    r"(?:19|20)\d{2}|present|current)|\d+\s+(?:months?|years?)))",
    re.IGNORECASE,
)
DESCRIPTION_PATTERN = re.compile(
    r"^\s*(?:responsibilities|description|duties)\s*[:\-]?\s*(.*?)\s*$",
    re.IGNORECASE,
)
PROJECT_SECTION_PATTERN = re.compile(
    r"^(?:(?:academic|personal|major|mini|final\s+year)\s+)?projects?\s*$",
    re.IGNORECASE,
)
PROJECT_NAME_PATTERN = re.compile(
    r"^\s*(?:(?:academic|personal|major|mini|final\s+year)\s+)?"
    r"project(?:\s+name)?\s*[:\-]\s*(.+?)\s*$",
    re.IGNORECASE,
)
TECHNOLOGY_PATTERN = re.compile(
    r"^\s*(?:technologies?|tools?|tech\s*stack|built\s+with)"
    r"\s*[:\-]\s*(.+?)\s*$",
    re.IGNORECASE,
)
CERTIFICATION_SECTION_PATTERN = re.compile(
    r"^(?:professional\s+)?(?:certifications?|certificates?|courses|credentials)\s*$",
    re.IGNORECASE,
)
CERTIFICATION_NAME_PATTERN = re.compile(
    r"^\s*(?:certification|certificate|credential)\s*[:\-]\s*(.+?)\s*$",
    re.IGNORECASE,
)
ISSUER_PATTERN = re.compile(
    r"^\s*(?:issuer|issuing\s+organization|organization|provider)"
    r"\s*[:\-]\s*(.+?)\s*$",
    re.IGNORECASE,
)
DATE_PATTERN = re.compile(
    r"\b(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+)?"
    r"(?:19|20)\d{2}\b|\b(?:0?[1-9]|1[0-2])[/-](?:19|20)?\d{2}\b",
    re.IGNORECASE,
)


SKILL_CATEGORIES = {
    "Programming": ["Python", "Java", "C++", "JavaScript"],
    "AI/ML": [
        "Machine Learning",
        "Deep Learning",
        "NLP",
        "Computer Vision",
        "Generative AI",
        "RAG",
    ],
    "Frameworks": ["Flask", "FastAPI", "React", "Node.js"],
    "Data": ["SQL", "MySQL", "Pandas", "NumPy"],
    "Cloud/DevOps": ["AWS", "Docker", "Git", "GitHub"],
}


def extract_candidate_name(resume_text: str) -> str:
    if not resume_text:
        return NOT_DETECTED

    match = NAME_PATTERN.search(resume_text)
    return match.group(1).strip() if match else NOT_DETECTED


def extract_email_address(resume_text: str) -> str:
    if not resume_text:
        return NOT_DETECTED

    match = EMAIL_PATTERN.search(resume_text)
    return match.group(0) if match else NOT_DETECTED


def extract_phone_number(resume_text: str) -> str:
    if not resume_text:
        return NOT_DETECTED

    for match in PHONE_PATTERN.finditer(resume_text):
        phone_number = match.group(0).strip()
        digit_count = len(re.sub(r"\D", "", phone_number))
        if 10 <= digit_count <= 15:
            return phone_number
    return NOT_DETECTED


def extract_candidate_information(resume_text: str) -> dict[str, str]:
    return {
        "name": extract_candidate_name(resume_text),
        "email": extract_email_address(resume_text),
        "phone": extract_phone_number(resume_text),
    }


def _extract_first_value(pattern: re.Pattern[str], resume_text: str) -> str:
    match = pattern.search(resume_text)
    return match.group(1).strip() if match else NOT_DETECTED


def extract_degree(resume_text: str) -> str:
    if not resume_text:
        return NOT_DETECTED

    labeled_degree = _extract_first_value(EDUCATION_LABEL_PATTERN, resume_text)
    if labeled_degree != NOT_DETECTED:
        return labeled_degree

    for pattern, degree in DEGREE_PATTERNS:
        if re.search(pattern, resume_text, flags=re.IGNORECASE):
            return degree
    return NOT_DETECTED


def extract_college_or_university(resume_text: str) -> str:
    if not resume_text:
        return NOT_DETECTED

    labeled_institution = _extract_first_value(
        INSTITUTION_LABEL_PATTERN,
        resume_text,
    )
    if labeled_institution != NOT_DETECTED:
        return labeled_institution

    match = INSTITUTION_LINE_PATTERN.search(resume_text)
    return match.group(1).strip() if match else NOT_DETECTED


def extract_field_or_specialization(resume_text: str) -> str:
    if not resume_text:
        return NOT_DETECTED

    labeled_field = _extract_first_value(FIELD_LABEL_PATTERN, resume_text)
    if labeled_field != NOT_DETECTED:
        return labeled_field

    match = DEGREE_CONTEXT_PATTERN.search(resume_text)
    if match:
        field_match = re.search(
            r"\b(?:in|majoring\s+in|with\s+speciali[sz]ation\s+in)\s+"
            r"([A-Za-z][A-Za-z &/.-]{1,79})",
            match.group(0),
            flags=re.IGNORECASE,
        )
        if field_match:
            return field_match.group(1).strip(" .,-")
    return NOT_DETECTED


def extract_graduation_year(resume_text: str) -> str:
    if not resume_text:
        return NOT_DETECTED

    labeled_year = _extract_first_value(
        GRADUATION_YEAR_LABEL_PATTERN,
        resume_text,
    )
    if labeled_year != NOT_DETECTED:
        return labeled_year

    for line in DEGREE_CONTEXT_PATTERN.findall(resume_text):
        year_match = YEAR_PATTERN.search(line)
        if year_match:
            return year_match.group(1)
    return NOT_DETECTED


def extract_education_information(resume_text: str) -> dict[str, str]:
    return {
        "degree": extract_degree(resume_text),
        "college_or_university": extract_college_or_university(resume_text),
        "field_or_specialization": extract_field_or_specialization(resume_text),
        "graduation_year": extract_graduation_year(resume_text),
    }


def _experience_lines(resume_text: str) -> list[str]:
    lines = resume_text.splitlines()
    section_start = next(
        (
            index
            for index, line in enumerate(lines)
            if EXPERIENCE_SECTION_PATTERN.match(line.strip())
        ),
        None,
    )
    if section_start is None:
        return lines

    section_end = next(
        (
            index
            for index in range(section_start + 1, len(lines))
            if END_SECTION_PATTERN.match(lines[index].strip())
        ),
        len(lines),
    )
    return lines[section_start + 1:section_end]


def _is_role_line(line: str) -> bool:
    clean_line = line.strip(" \t•*-")
    return bool(clean_line and len(clean_line) <= 120 and ROLE_PATTERN.search(clean_line))


def _extract_inline_role_and_company(line: str) -> tuple[str, str]:
    clean_line = line.strip(" \t•*-")
    clean_line = re.sub(r"^\s*(?:role|position|title)\s*[:\-]\s*", "", clean_line, flags=re.IGNORECASE)

    inline_match = re.match(r"(.+?)\s+at\s+(.+)$", clean_line, flags=re.IGNORECASE)
    if inline_match:
        return inline_match.group(1).strip(), inline_match.group(2).strip()

    if "|" in clean_line:
        role, company = clean_line.split("|", maxsplit=1)
        return role.strip(), company.strip()
    return clean_line, NOT_DETECTED


def _extract_experience_entry(lines: list[str]) -> dict[str, str]:
    role, company = _extract_inline_role_and_company(lines[0])
    duration = NOT_DETECTED
    description_lines: list[str] = []
    description_started = False

    for line in lines[1:]:
        clean_line = line.strip()
        if not clean_line:
            continue

        company_match = COMPANY_LABEL_PATTERN.match(clean_line)
        if company_match:
            company = company_match.group(1).strip()
            continue

        duration_match = DURATION_PATTERN.search(clean_line)
        if duration_match:
            duration = duration_match.group("duration").strip()
            continue

        description_match = DESCRIPTION_PATTERN.match(clean_line)
        if description_match:
            description_started = True
            if description_match.group(1):
                description_lines.append(description_match.group(1).strip())
            continue

        if company == NOT_DETECTED and not clean_line.startswith(("-", "•", "*")):
            company = clean_line
            continue

        if clean_line.startswith(("-", "•", "*")):
            description_started = True
            description_lines.append(clean_line.lstrip("-•* ").strip())
        elif description_started:
            description_lines.append(clean_line)

    return {
        "role": role,
        "company": company,
        "duration": duration,
        "description": " ".join(description_lines) or NOT_DETECTED,
    }


def extract_experience_information(
    resume_text: str,
) -> list[dict[str, str]] | str:
    if not resume_text:
        return "No experience detected"

    lines = _experience_lines(resume_text)
    role_indexes = [
        index for index, line in enumerate(lines) if _is_role_line(line)
    ]
    if not role_indexes:
        return "No experience detected"

    experiences = []
    for index, role_index in enumerate(role_indexes):
        next_role_index = (
            role_indexes[index + 1]
            if index + 1 < len(role_indexes)
            else len(lines)
        )
        experiences.append(
            _extract_experience_entry(lines[role_index:next_role_index])
        )
    return experiences


def _section_content_lines(
    resume_text: str,
    section_pattern: re.Pattern[str],
) -> list[str]:
    lines = resume_text.splitlines()
    section_start = next(
        (
            index
            for index, line in enumerate(lines)
            if section_pattern.match(line.strip())
        ),
        None,
    )
    if section_start is None:
        return []

    section_end = next(
        (
            index
            for index in range(section_start + 1, len(lines))
            if END_SECTION_PATTERN.match(lines[index].strip())
        ),
        len(lines),
    )
    return lines[section_start + 1:section_end]


def _non_empty_blocks(lines: list[str]) -> list[list[str]]:
    blocks: list[list[str]] = []
    current_block: list[str] = []
    for line in lines:
        if line.strip():
            current_block.append(line)
        elif current_block:
            blocks.append(current_block)
            current_block = []
    if current_block:
        blocks.append(current_block)
    return blocks


def _is_project_header(line: str, next_line: str = "") -> bool:
    clean_line = line.strip(" \t•*-")
    if not clean_line or len(clean_line) > 120:
        return False
    if PROJECT_NAME_PATTERN.match(clean_line) or "|" in clean_line:
        return True
    return bool(next_line and (TECHNOLOGY_PATTERN.match(next_line) or DESCRIPTION_PATTERN.match(next_line)))


def _extract_project_entry(lines: list[str]) -> dict[str, str]:
    first_line = lines[0].strip(" \t•*-")
    name_match = PROJECT_NAME_PATTERN.match(first_line)
    if name_match:
        project_name = name_match.group(1).strip()
        inline_technologies = ""
    elif "|" in first_line:
        project_name, inline_technologies = first_line.split("|", maxsplit=1)
        project_name = project_name.strip()
        inline_technologies = inline_technologies.strip()
    else:
        project_name = first_line
        inline_technologies = ""

    technologies = inline_technologies or NOT_DETECTED
    description_lines: list[str] = []
    for line in lines[1:]:
        clean_line = line.strip()
        if not clean_line:
            continue

        technology_match = TECHNOLOGY_PATTERN.match(clean_line)
        if technology_match:
            technologies = technology_match.group(1).strip()
            continue

        description_match = DESCRIPTION_PATTERN.match(clean_line)
        if description_match:
            if description_match.group(1):
                description_lines.append(description_match.group(1).strip())
            continue

        if clean_line.startswith(("-", "•", "*")):
            description_lines.append(clean_line.lstrip("-•* ").strip())

    return {
        "name": project_name,
        "technologies": technologies,
        "description": " ".join(description_lines) or NOT_DETECTED,
    }


def extract_project_information(
    resume_text: str,
) -> list[dict[str, str]] | str:
    if not resume_text:
        return "No projects detected"

    project_lines = _section_content_lines(resume_text, PROJECT_SECTION_PATTERN)
    if not project_lines:
        return "No projects detected"

    header_indexes = [
        index
        for index, line in enumerate(project_lines)
        if _is_project_header(
            line,
            project_lines[index + 1].strip() if index + 1 < len(project_lines) else "",
        )
    ]
    if header_indexes:
        entries = []
        for index, header_index in enumerate(header_indexes):
            next_header_index = (
                header_indexes[index + 1]
                if index + 1 < len(header_indexes)
                else len(project_lines)
            )
            entries.append(
                _extract_project_entry(project_lines[header_index:next_header_index])
            )
        return entries

    blocks = _non_empty_blocks(project_lines)
    return [_extract_project_entry(block) for block in blocks if block]


def _extract_certification_entry(lines: list[str]) -> dict[str, str]:
    first_line = lines[0].strip(" \t•*-")
    name_match = CERTIFICATION_NAME_PATTERN.match(first_line)
    if name_match:
        certification_name = name_match.group(1).strip()
        inline_parts: list[str] = []
    else:
        inline_parts = [part.strip() for part in first_line.split("|")]
        certification_name = inline_parts.pop(0)

    issuer = NOT_DETECTED
    date = NOT_DETECTED
    for part in inline_parts:
        if DATE_PATTERN.search(part):
            date = DATE_PATTERN.search(part).group(0)
        elif issuer == NOT_DETECTED:
            issuer = part

    if " - " in certification_name and issuer == NOT_DETECTED:
        certification_name, issuer = [
            part.strip() for part in certification_name.split(" - ", maxsplit=1)
        ]

    for line in lines[1:]:
        clean_line = line.strip()
        if not clean_line:
            continue

        issuer_match = ISSUER_PATTERN.match(clean_line)
        if issuer_match:
            issuer = issuer_match.group(1).strip()
            continue

        date_match = DATE_PATTERN.search(clean_line)
        if date_match:
            date = date_match.group(0)
        elif issuer == NOT_DETECTED:
            issuer = clean_line

    return {
        "name": certification_name,
        "issuer": issuer,
        "date": date,
    }


def extract_certification_information(
    resume_text: str,
) -> list[dict[str, str]] | str:
    if not resume_text:
        return "No certifications detected"

    certification_lines = _section_content_lines(
        resume_text,
        CERTIFICATION_SECTION_PATTERN,
    )
    if not certification_lines:
        return "No certifications detected"

    blocks = _non_empty_blocks(certification_lines)
    if len(blocks) == 1 and len(blocks[0]) > 1:
        blocks = [[line] for line in blocks[0] if line.strip()]
    certifications = [_extract_certification_entry(block) for block in blocks if block]
    return certifications or "No certifications detected"


def _skill_appears(skill: str, resume_text: str) -> bool:
    pattern = rf"(?<!\w){re.escape(skill)}(?!\w)"
    return re.search(pattern, resume_text, flags=re.IGNORECASE) is not None


def _detect_category_skills(skills: list[str], resume_text: str) -> list[str]:
    return [skill for skill in skills if _skill_appears(skill, resume_text)]


def detect_skills(resume_text: str) -> dict[str, list[str]]:
    if not resume_text:
        return {category: [] for category in SKILL_CATEGORIES}

    return {
        category: _detect_category_skills(skills, resume_text)
        for category, skills in SKILL_CATEGORIES.items()
    }
