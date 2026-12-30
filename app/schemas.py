from dataclasses import dataclass, field


@dataclass
class Question:
    text: str
    answer: str
    page: int
    evidence: str
    options: list[str] = field(default_factory=list)

    def __post_init__(self):
        if not self.text.strip():
            raise ValueError("question text is empty")
        if not self.answer.strip():
            raise ValueError("answer is empty")
        if not self.evidence.strip():
            raise ValueError("evidence is empty")
        if self.page < 1:
            raise ValueError("page must be 1 or greater")
        if self.options and self.answer not in self.options:
            raise ValueError("answer must be one of the options")
        


@dataclass
class ExistingQuestion:
    number: int
    text: str
    options: list[str] = field(default_factory=list)
    answer: str | None = None