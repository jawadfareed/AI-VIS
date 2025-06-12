from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
import random

# Load the pre-trained tokenizer and model
tokenizer = AutoTokenizer.from_pretrained("allenai/t5-small-squad2-question-generation")
model = AutoModelForSeq2SeqLM.from_pretrained("allenai/t5-small-squad2-question-generation")

def generate_question(context, max_length=70, num_return_sequences=1):
    """
    Generates a question based on the provided context using the T5 model.
    Increased max_length slightly for potentially more diverse questions.
    """
    input_ids = tokenizer.encode(context, return_tensors="pt")
    res = model.generate(
        input_ids,
        max_length=max_length,
        num_return_sequences=num_return_sequences,
        do_sample=True,
        top_k=75,  # Increased top_k for more diverse token sampling
        top_p=0.98, # Adjusted top_p for a wider sampling distribution
        temperature=1.0 # Added temperature for more varied outputs
    )
    output = tokenizer.batch_decode(res, skip_special_tokens=True)
    return output[0] if output else "Could not generate a question."

def get_python_developer_context(difficulty):
    """
    Provides a consolidated, richer context string for generating Python developer questions
    based on the selected difficulty. These prompts are significantly enhanced to reduce repetition.
    """
    prompts = {
        "easy": (
            "Python basics for beginners: fundamental data types such as **integers, floats, strings, and booleans**; "
            "understanding **variable declaration and assignment**. "
            "Simple **arithmetic operations like addition, subtraction, multiplication, division**, and **operator precedence** rules. "
            "Using **'if' and 'else' statements for basic conditional logic**. "
            "Implementing **'for' loops to iterate over lists, ranges**, or simple sequences. "
            "The purpose and proper use of **comments** within Python code. "
            "Identifying and correcting **common syntax errors** such as missing colons, incorrect indentation, or misplaced parentheses. "
            "Resolving **TypeError** when trying to concatenate incompatible data types (e.g., string + integer). "
            "Debugging **IndexError** when accessing elements beyond a list's bounds. "
            "Conceptual understanding of **dynamic typing** in Python. "
            "The role of the **Python interpreter** in executing scripts. "
            "The importance of **code readability** and PEP 8 guidelines at an introductory level."
        ),
        "medium": (
            "Intermediate Python concepts: defining and calling **functions with arguments and return values**. "
            "Understanding and implementing **list comprehensions for filtering, mapping, and transforming data**. "
            "Working with **dictionaries** for key-value pairs, including adding, updating, and accessing elements. "
            "Handling common **exceptions (e.g., ValueError, TypeError, KeyError)** using `try`, `except`, `else`, and `finally` blocks. "
            "Introduction to **Object-Oriented Programming (OOP)** in Python: **classes, objects, attributes, and methods**. "
            "The purpose of the `__init__` method and basic instance creation. "
            "Differences between **mutable (lists, dictionaries) and immutable (strings, tuples)** data types, with practical examples. "
            "Debugging **logical errors** in functions designed for sorting, searching, or basic data manipulation. "
            "Identifying and fixing **infinite loops** in `while` statements. "
            "Understanding **variable scope (local, global, nonlocal)** and its implications within functions. "
            "The concept of **encapsulation** in OOP. "
            "Using and creating **Python modules and packages** for code organization and reusability."
        ),
        "hard": (
            "Advanced Python development topics: Implementing **complex algorithms** such as **graph traversal (Depth-First Search, Breadth-First Search)**, "
            "sorting algorithms beyond basic bubble sort, or **dynamic programming solutions**. "
            "Designing and implementing **custom data structures** like **linked lists, binary trees, heaps, or hash tables**. "
            "Deep understanding of **recursion**, including tail recursion and solving problems like the N-Queens problem or Tower of Hanoi. "
            "Exploring **concurrency and parallelism** in Python: **threading, multiprocessing, and the Global Interpreter Lock (GIL)** and its impact. "
            "Introduction to **asynchronous programming** with **`asyncio` (async/await)**, coroutines, and event loops. "
            "Advanced Python features: **decorators, generators, context managers (with statement)**, and their practical applications. "
            "Understanding **metaclasses** and their role in advanced framework design and class creation. "
            "Debugging and optimizing performance: **profiling tools**, identifying **memory leaks**, and strategies for **code optimization**. "
            "Diagnosing and fixing **race conditions** and deadlocks in concurrent applications. "
            "Architectural patterns and principles: **design patterns (Singleton, Factory, Observer)**, **SOLID principles**, and **dependency injection**. "
            "Strategies for **large-scale project structure, dependency management (e.g., Poetry, Pipenv), and virtual environments** for complex Python applications."
        )
    }
    
    return prompts.get(difficulty, "")

def main():
    """
    Main function to interact with the user and generate questions.
    """
    print("Welcome to the Python Developer Question Generator!")
    print("---")

    while True:
        print("\nChoose a difficulty level:")
        print("1. Easy")
        print("2. Medium")
        print("3. Hard") 
        print("4. Exit")

        difficulty_choice = input("Enter your choice (1-4): ")

        if difficulty_choice == '4':
            print("Exiting the question generator. Goodbye!")
            break

        difficulty_map = {'1': 'easy', '2': 'medium', '3': 'hard'}
        selected_difficulty = difficulty_map.get(difficulty_choice)

        if not selected_difficulty:
            print("Invalid difficulty choice. Please try again.")
            continue

        print(f"\nGenerating a **{selected_difficulty.upper()}** question for Python developers...")
        
        context_for_question = get_python_developer_context(selected_difficulty)

        if context_for_question:
            question = generate_question(context_for_question)
            print("\n**Generated Question:**")
            print(f"- {question}")
            print(f"\n(Generated from a comprehensive '{selected_difficulty}' context.)")
        else:
            print("No suitable context found for your selection. Please try different options.")
        
        print("\n---")

if __name__ == "__main__":
    main()