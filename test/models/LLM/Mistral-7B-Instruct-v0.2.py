import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

# Set device
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
if device.type == "cuda":
    print(f"Running on GPU: {torch.cuda.get_device_name(0)}")
else:
    print("Running on CPU")

# Load model and tokenizer
model_id = "mistralai/Mistral-7B-Instruct-v0.2"
tokenizer = AutoTokenizer.from_pretrained(model_id)
model = AutoModelForCausalLM.from_pretrained(model_id, torch_dtype=torch.float16).to(device)

# Job description
job_description = """
We are seeking a skilled Python Developer to join our backend engineering team. 
The ideal candidate will have experience with RESTful APIs, Django or Flask frameworks, 
database management with PostgreSQL or MongoDB, and working knowledge of version control systems like Git. 
Familiarity with testing frameworks such as pytest is a plus.
"""

# Mistral-style prompt (no system message formatting needed)
prompt = f"""Generate exactly 15 technical interview questions for a Python developer.

Job Description:
\"\"\"{job_description}\"\"\"

Structure:
1–5: Basic-level (Python syntax, data types, simple functions)
6–10: Medium-level (include short buggy code snippets to fix)
11–15: Hard-level (ask candidate to write or explain Django/Flask backend logic)

Only return the questions, clearly numbered from 1 to 15. Do not include any answers or explanations.
"""

# Tokenize
inputs = tokenizer(prompt, return_tensors="pt").to(device)

# Generate
with torch.no_grad():
    outputs = model.generate(
        **inputs,
        max_new_tokens=600,
        do_sample=True,
        temperature=0.7,
        top_p=0.95,
        pad_token_id=tokenizer.eos_token_id
    )

# Decode
result = tokenizer.decode(outputs[0], skip_special_tokens=True)

# Extract questions
lines = result.splitlines()
questions = [line.strip() for line in lines if line.strip().startswith(tuple(str(i) + '.' for i in range(1, 16)))]

# Group by difficulty
basic = questions[:5]
medium = questions[5:10]
hard = questions[10:15]

# Display output
print("\n--- Basic Questions ---")
for q in basic:
    print(q)

print("\n--- Medium Questions ---")
for q in medium:
    print(q)

print("\n--- Hard Questions ---")
for q in hard:
    print(q)
