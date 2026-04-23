import re
import time
from transformers import T5ForConditionalGeneration, T5Tokenizer
from transformers.utils.logging import disable_progress_bar

# ── Model (lazy-loaded, cached) ───────────────────────────────────────────────

_model = None
_tokenizer = None
_loaded_model_name = None
disable_progress_bar()


def get_model(model_name: str = "google/flan-t5-base"):
    global _model, _tokenizer, _loaded_model_name
    if _model is None or _loaded_model_name != model_name:
        disable_progress_bar()
        _tokenizer = T5Tokenizer.from_pretrained(model_name)
        _model = T5ForConditionalGeneration.from_pretrained(model_name)
        _loaded_model_name = model_name
    return _model, _tokenizer


def run_model(prompt: str, model_name: str = "google/flan-t5-base") -> str:
    """Run a prompt through the T5 model and return decoded text."""
    model, tokenizer = get_model(model_name)
    inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=2048)
    outputs = model.generate(
        inputs["input_ids"],
        max_new_tokens=160,
        do_sample=False,
        num_beams=1,
    )
    return tokenizer.decode(outputs[0], skip_special_tokens=True)


# ── Q&A Parser ────────────────────────────────────────────────────────────────

def parse_multiple_flashcards(text: str) -> list[dict]:
    """Parse Q:/A: style flashcards with optional numbered tags and difficulty."""
    flashcards = []
    
    # Split by Qn: or Q:
    blocks = re.split(r'(?:^|\n)Q(?:[\d]+)?\s*:', text)
    
    card_id = 1
    for block in blocks:
        if not block.strip():
            continue
            
        # Try finding Answer and optional Difficulty
        a_match = re.split(r'(?:^|\n)A(?:[\d]+)?\s*:', block)
        if len(a_match) < 2:
            continue
            
        question = a_match[0].strip()
        ans_part = a_match[1]
        
        diff_match = re.split(r'(?:^|\n)Difficulty\s*:', ans_part, flags=re.IGNORECASE)
        answer = diff_match[0].strip()
        
        difficulty = "Medium"
        if len(diff_match) > 1:
            diff_str = diff_match[1].strip().split()[0].title()
            if diff_str in ["Easy", "Medium", "Hard"]:
                difficulty = diff_str
                
        if question and answer:
            flashcards.append({
                "id": card_id,
                "question": question,
                "answer": answer,
                "type": "qa", 
                "difficulty": difficulty
            })
            card_id += 1
            
    return flashcards


def _normalize_question(question: str) -> str:
    return re.sub(r"\s+", " ", question.strip().lower())


def _build_single_card_prompt(text: str, existing_questions: list[str]) -> str:
    used_questions = "\n".join(f"- {question}" for question in existing_questions) or "- None yet"
    return f"""You are an expert teacher.

Create exactly 1 high-quality flashcard from the given text.

RULES:
- The flashcard must cover an important concept not already used
- Do NOT repeat or closely paraphrase any existing question
- Do NOT copy text directly
- Keep the answer SHORT (1-2 lines only)
- Return only one flashcard in the exact format below

ALREADY USED QUESTIONS:
{used_questions}

FORMAT (STRICT):
Q: <question>
A: <answer>

TEXT:
{text}
"""


def _sentence_chunks(text: str) -> list[str]:
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    return [sentence.strip() for sentence in sentences if len(sentence.strip()) > 25]


def _heuristic_card_from_sentence(sentence: str):
    cleaned = sentence.strip().rstrip(".")
    patterns = [
        (r"^(.+?) is the process by which (.+)$", "What is the process by which {0}?", "{1}."),
        (r"^(.+?) is (.+)$", "What is {0}?", "{1}."),
        (r"^(.+?) are (.+)$", "What are {0}?", "{1}."),
        (r"^(.+?) uses (.+?) to (.+)$", "What does {0} use?", "{1} to {2}."),
        (r"^(.+?) use (.+?) to (.+)$", "What do {0} use?", "{1} to {2}."),
        (r"^(.+?) produces (.+)$", "What does {0} produce?", "{1}."),
        (r"^(.+?) produce (.+)$", "What do {0} produce?", "{1}."),
        (r"^(.+?) occurs in (.+)$", "Where does {0} occur?", "{1}."),
        (r"^(.+?) happen in (.+)$", "Where do {0} happen?", "{1}."),
        (r"^(.+?) happens in (.+)$", "Where does {0} happen?", "{1}."),
    ]

    for pattern, q_template, a_template in patterns:
        match = re.match(pattern, cleaned, flags=re.IGNORECASE)
        if match:
            groups = [part.strip() for part in match.groups()]
            question = q_template.format(*groups)
            answer = a_template.format(*groups)
            return question, answer

    words = cleaned.split()
    if len(words) < 6:
        return None

    topic = " ".join(words[: min(5, len(words))])
    return f"What is a key idea about {topic}?", cleaned + "."


def _heuristic_flashcards_from_text(text: str, desired_count: int, existing_questions: list[str] | None = None) -> list[dict]:
    flashcards = []
    seen_questions = {_normalize_question(question) for question in (existing_questions or [])}

    for sentence in _sentence_chunks(text):
        card = _heuristic_card_from_sentence(sentence)
        if not card:
            continue

        question, answer = card
        normalized_question = _normalize_question(question)
        if normalized_question in seen_questions:
            continue

        seen_questions.add(normalized_question)
        flashcards.append({
            "id": len(flashcards) + 1,
            "question": question,
            "answer": answer[:180],
            "type": "qa",
            "difficulty": "Medium",
        })

        if len(flashcards) >= desired_count:
            break

    return flashcards


# ── Main Generator ────────────────────────────────────────────────────────────

def generate_flashcards(
    text: str,
    num_cards: int = 10,
    question_types: list[str] | None = None,
    model_name: str = "google/flan-t5-base",
) -> list[dict]:
    """
    Generate flashcards using repeated single-card passes for better reliability.
    """
    if question_types is None:
        question_types = ["qa"]

    # Pre-load model once
    get_model(model_name)

    truncated_text = text[:3500] 
    target_cards = max(5, num_cards)
    max_cards = min(target_cards, 8)
    generation_deadline = time.time() + 12

    flashcards = []
    seen_questions = set()
    last_result = ""

    # Keep LLM work bounded so the UI does not appear stuck for a long time.
    max_llm_cards = 2 if "base" in model_name else 3
    for _ in range(max_llm_cards):
        if len(flashcards) >= max_cards:
            break
        if time.time() >= generation_deadline:
            break

        prompt = _build_single_card_prompt(
            truncated_text,
            [card["question"] for card in flashcards],
        )
        last_result = run_model(prompt, model_name)
        parsed_cards = parse_multiple_flashcards(last_result)

        if not parsed_cards:
            continue

        card = parsed_cards[0]
        normalized_question = _normalize_question(card["question"])
        if normalized_question in seen_questions:
            continue

        seen_questions.add(normalized_question)
        flashcards.append({
            "id": len(flashcards) + 1,
            "question": card["question"],
            "answer": card["answer"],
            "type": "qa",
            "difficulty": card.get("difficulty", "Medium"),
        })
    
    # If the model fails to return any properly formatted cards, fallback safely
    if not flashcards:
        # Fallback to crude parsing
        lines = last_result.splitlines()
        q = "What is the key insight discussed?"
        a = last_result[:200]
        if len(lines) >= 2:
            q = lines[0]
            a = "\n".join(lines[1:])
            
        flashcards.append({
            "id": 1,
            "question": q.replace("Q:", "").replace("Q1:", "").strip(),
            "answer": a.replace("A:", "").replace("A1:", "").strip(),
            "type": "qa",
            "difficulty": "Medium"
        })

    if len(flashcards) < max_cards:
        heuristic_cards = _heuristic_flashcards_from_text(
            truncated_text,
            desired_count=max_cards - len(flashcards),
            existing_questions=[card["question"] for card in flashcards],
        )
        next_id = len(flashcards) + 1
        for card in heuristic_cards:
            card["id"] = next_id
            flashcards.append(card)
            next_id += 1

    # Re-apply the requested specific types randomly
    for i, card in enumerate(flashcards):
        card["type"] = question_types[i % len(question_types)]
    
    return flashcards
