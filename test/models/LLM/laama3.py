from transformers import AutoTokenizer, AutoModelForCausalLM
from huggingface_hub import login
import torch

# Authenticate with Hugging Face Hub
login(token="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")

# ✅ Explicit device setup
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
if device.type == "cuda":
    print(f"Running on GPU: {torch.cuda.get_device_name(0)}")
else:
    print("Running on CPU")

# Load model and tokenizer
model_id = "meta-llama/Llama-3.1-8B"
tokenizer = AutoTokenizer.from_pretrained(model_id)
tokenizer.pad_token = tokenizer.eos_token  # ✅ Fix padding issue

model = AutoModelForCausalLM.from_pretrained(
    model_id,
    torch_dtype=torch.float16,
    device_map={"": device},
    attn_implementation="sdpa"
)

# Function to generate interview questions
def generate_questions_by_difficulty(job_role: str, difficulty: str, num_questions: int = 5) -> list:
    prompt = f"""<|begin_of_text|><|start_header_id|>system<|end_header_id|>
You are an expert technical interviewer. Generate {num_questions} {difficulty}-level interview questions for the position of {job_role}.
Return ONLY the numbered questions, without any extra explanation or commentary.<|eot_id|>
<|start_header_id|>assistant<|end_header_id|>
1."""

    # Tokenize and move input to the same device
    inputs = tokenizer(prompt, return_tensors="pt", padding=True, truncation=True).to(device)

    # Generate output
    outputs = model.generate(
        **inputs,
        max_new_tokens=300,
        temperature=0.7,
        top_p=0.9,
        do_sample=True,
        num_return_sequences=1,
        pad_token_id=tokenizer.eos_token_id,
        eos_token_id=tokenizer.eos_token_id
    )

    # Decode result
    generated_text = tokenizer.decode(outputs[0], skip_special_tokens=True)

    # Extract numbered questions
    questions = [
        q.strip() for q in generated_text.split("\n")
        if q.strip() and q.strip()[0].isdigit()
    ]

    return questions[:num_questions]

# Main logic with dictionary storage
if __name__ == "__main__":
    job_title = "Python Developer with Django experience"
    difficulties = ["easy", "medium", "hard"]
    questions_dict = {}

    for level in difficulties:
        questions_dict[level] = generate_questions_by_difficulty(job_title, difficulty=level)

    # Display the result
    for level, questions in questions_dict.items():
        print(f"\n--- {level.capitalize()} Questions ---")
        for i, question in enumerate(questions, 1):
            print(f"{i}. {question}")
