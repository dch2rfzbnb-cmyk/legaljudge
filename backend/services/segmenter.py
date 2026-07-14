import re
from dataclasses import dataclass


SECTION_PATTERNS = {
    "parties": re.compile(
        r"(сторон[ыи]|заказчик|исполнитель|поставщик|покупатель|арендатор|арендодатель)",
        re.IGNORECASE,
    ),
    "subject": re.compile(r"(предмет\s+договора|предмет\s+соглашения)", re.IGNORECASE),
    "obligations": re.compile(r"(обязательства|права\s+и\s+обязанности)", re.IGNORECASE),
    "liability": re.compile(r"(ответственност|санкци|неустойк|штраф)", re.IGNORECASE),
    "terms": re.compile(r"(срок[иа]?\s+|порядок\s+оплаты|расчёт|оплат)", re.IGNORECASE),
    "requisites": re.compile(r"(реквизит|подпис|печат)", re.IGNORECASE),
}


@dataclass
class DocumentSegments:
    full_text: str
    sections: dict[str, str]

    def to_prompt_block(self) -> str:
        lines = ["=== ПОЛНЫЙ ТЕКСТ ДОКУМЕНТА ===", self.full_text[:8000], ""]
        if self.sections:
            lines.append("=== ИЗВЛЕЧЁННЫЕ РАЗДЕЛЫ ===")
            for name, text in self.sections.items():
                if text:
                    lines.append(f"[{name.upper()}]")
                    lines.append(text[:1000])
                    lines.append("")
        return "\n".join(lines)


def segment_document(text: str) -> DocumentSegments:
    paragraphs = re.split(r"\n{2,}", text)
    sections: dict[str, list[str]] = {k: [] for k in SECTION_PATTERNS}

    for para in paragraphs:
        for section_name, pattern in SECTION_PATTERNS.items():
            if pattern.search(para):
                sections[section_name].append(para.strip())

    return DocumentSegments(
        full_text=text,
        sections={k: "\n".join(v) for k, v in sections.items()},
    )
