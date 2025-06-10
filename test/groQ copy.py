import os
from groq import Groq

class GroqQuestionGenerator:
    """A class to generate and score questions using the Groq SDK."""
    
    def __init__(self, api_key: str = None):
        api_key = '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'
        if not api_key:
            raise ValueError("Groq API key is required.")
        
        self.client = Groq(api_key=api_key)
        self.model = "llama3-70b-8192"  # or update to latest available model

    def generate_question(self, topic: str, difficulty: str = "medium", question_type: str = "open-ended") -> str:
        prompt = self._create_prompt(topic, difficulty, question_type)

        chat_completion = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are a helpful educational assistant that generates thoughtful questions."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=300
        )

        return chat_completion.choices[0].message.content.strip()

    def _create_prompt(self, topic: str, difficulty: str, question_type: str) -> str:
        return (
            f"Generate a {difficulty} {question_type} question about {topic}.\n"
            f"The question should be:\n"
            f"- Clear and concise\n"
            f"- Thought-provoking\n"
            f"- Appropriate for {difficulty} difficulty level\n"
            f"- Formatted as a {question_type} question\n\n"
            f"Return only the question itself without any additional text or explanations."
        )

    def generate_quiz(self, topic: str, num_questions: int = 5, varying_difficulty: bool = True) -> list:
        difficulties = ["easy", "medium", "hard"]
        question_types = ["multiple-choice", "open-ended", "true-false"]

        quiz = []
        for i in range(num_questions):
            difficulty = difficulties[i % len(difficulties)] if varying_difficulty else "medium"
            q_type = question_types[i % len(question_types)] if varying_difficulty else "open-ended"

            question = self.generate_question(topic, difficulty, q_type)
            quiz.append({
                "question_number": i + 1,
                "question": question,
                "difficulty": difficulty,
                "type": q_type
            })

        return quiz

    def score_answer(self, question: str, answer: str) -> float:
        scoring_prompt = (
            f"Evaluate the relevance and correctness of the following answer to the given question.\n\n"
            f"Question: {question}\n"
            f"Answer: {answer}\n\n"
            f"Provide a score between 0 and 10 (10 being highly relevant and correct). "
            f"Respond only with the number, no explanation."
        )

        chat_completion = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are an expert evaluator that scores answers to questions."},
                {"role": "user", "content": scoring_prompt}
            ],
            temperature=0,
            max_tokens=10
        )

        raw_score = chat_completion.choices[0].message.content.strip()
        try:
            return float(raw_score)
        except ValueError:
            print(f"Invalid score received: {raw_score}")
            return -1.0


# Example usage
if __name__ == "__main__":
    generator = GroqQuestionGenerator()  # Reads from GROQ_API_KEY env var

    # Generate a question
    question = generator.generate_question("quantum computing", "hard", "open-ended")
    print("Generated Question:", question)

    # Sample answer
    answer = "Quantum computing uses quantum bits to perform computations much faster than classical computers for specific tasks."

    # Score the answer
    score = generator.score_answer(question, answer)
    print("Answer Score:", score)
