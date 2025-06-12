from transformers import pipeline

# Initialize the pipeline for text-to-text generation with the QG model
generator = pipeline("text2text-generation", model="valhalla/t5-small-e2e-qg")

# Example topic/context about a Python concept
context = ("In Python, a list comprehension is a compact way to process all or part of the elements "
           "in a sequence and construct a new list based on an arbitrary expression.")

# Generate a question from the given context
result = generator(context, max_length=64)[0]["generated_text"]

print("Generated interview question:", result)

