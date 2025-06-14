import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

# Set device
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
if device.type == "cuda":
    print(f"Running on GPU: {torch.cuda.get_device_name(0)}")
else:
    print("Running on CPU")

# Load model and tokenizer
model = AutoModelForCausalLM.from_pretrained(
    "microsoft/phi-2",
    torch_dtype=torch.float16,
    trust_remote_code=True
).to(device)

tokenizer = AutoTokenizer.from_pretrained("microsoft/phi-2", trust_remote_code=True)
tokenizer.pad_token = tokenizer.eos_token  # Required for padding

# Job description
job_description = """
We are seeking a skilled Python Developer to join our backend engineering team. 
The ideal candidate will have experience with RESTful APIs, Django or Flask frameworks, 
database management with PostgreSQL or MongoDB, and working knowledge of version control systems like Git. 
Familiarity with testing frameworks such as pytest is a plus.
"""

# Simplified prompt for better Phi-2 performance
prompt = f"""Generate 5 interview questions for a Python developer based on the following job description:

{job_description}

Questions 1–5: Basic-level (syntax, functions, data types)

Only return the questions, numbered from 1 to 5. No answers, no explanations.
1."""

# Tokenize
inputs = tokenizer(prompt, return_tensors="pt", padding=True, truncation=True).to(device)

# Generate
outputs = model.generate(
    **inputs,
    max_new_tokens=500,
    do_sample=True,
    temperature=0.7,
    top_p=0.95,
    pad_token_id=tokenizer.pad_token_id
)

# Decode output
text = tokenizer.decode(outputs[0], skip_special_tokens=True)

# Extract questions
lines = text.splitlines()
questions = [line.strip() for line in lines if line.strip().startswith(tuple(str(i) + '.' for i in range(1, 16)))]

# Divide into levels
basic = questions[:5]

# Print results
print("\n--- Basic Questions ---")
for q in basic:
    print(q)

