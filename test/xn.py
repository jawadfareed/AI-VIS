import time
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
import torch

# --- Global Model and Tokenizer (Loaded once) ---
tokenizer = None
model = None

def load_model_and_tokenizer():
    global tokenizer, model
    try:
        tokenizer = AutoTokenizer.from_pretrained("mrm8488/t5-base-finetuned-question-generation-ap")
        model = AutoModelForSeq2SeqLM.from_pretrained("mrm8488/t5-base-finetuned-question-generation-ap")
        model.eval()
    except Exception as e:
        print(f"Error loading model or tokenizer: {e}")
        exit(1)

def get_question(prompt: str, max_length: int = 200) -> str:
    if tokenizer is None or model is None:
        raise RuntimeError("Model and tokenizer must be loaded before generating questions.")

    input_text = f"answer: {prompt} </s>"
    features = tokenizer([input_text], return_tensors='pt')

    with torch.no_grad():
        output_ids = model.generate(
            input_ids=features["input_ids"],
            attention_mask=features["attention_mask"],
            max_length=max_length,
            num_beams=4,
            early_stopping=True
        )
    return tokenizer.decode(output_ids[0], skip_special_tokens=True)


# --- Curated Prompts ---
EASY_CONCEPTS = [
    "Write a Python function to check if a given string is an anagram of another string (e.g., 'listen' and 'silent').",
    # … more …
]

MEDIUM_CONCEPTS = [
    "Design and implement a Python class `LinkedList` (singly linked list) with methods for `append`, `prepend`, `delete_node` by value, `find_node`, and `print_list`. Explain time complexities and handle edge cases for an empty list.",
    # … more …
]

HARD_CONCEPTS = [
    "Design and implement a complete LRU (Least Recently Used) Cache system in Python from scratch with O(1) `get` and `put`.",
    # … more …
]


def generate_interview_questions():
    load_model_and_tokenizer()
    print("\nGenerating one question for each difficulty level:\n")

    # Easy
    easy_prompt = EASY_CONCEPTS[0]
    print("Easy Prompt:")
    print("  →", easy_prompt)
    easy_question = get_question(easy_prompt)
    print("Generated Question (Easy):")
    print("  ", easy_question, "\n")

    # Medium
    medium_prompt = MEDIUM_CONCEPTS[0]
    print("Medium Prompt:")
    print("  →", medium_prompt)
    medium_question = get_question(medium_prompt)
    print("Generated Question (Medium):")
    print("  ", medium_question, "\n")

    # Hard
    hard_prompt = HARD_CONCEPTS[0]
    print("Hard Prompt:")
    print("  →", hard_prompt)
    hard_question = get_question(hard_prompt)
    print("Generated Question (Hard):")
    print("  ", hard_question, "\n")

    print("--- Question Generation Complete ---")


if __name__ == "__main__":
    generate_interview_questions()
