from transformers import T5Tokenizer, T5ForConditionalGeneration

# 載入模型與 tokenizer
model_name = "Avinash250325/T5BaseQuestionGeneration"
tokenizer = T5Tokenizer.from_pretrained(model_name)
model = T5ForConditionalGeneration.from_pretrained(model_name)

# 輸入格式函式
def format_prompt(qtype, difficulty, context, answer=""):
    answer_part = f"[{answer}]" if answer else ""
    return f"<extra_id_97>{qtype} <extra_id_98>{difficulty} <extra_id_99>{answer_part} {context}"

# Python Developer 職缺描述
context = (
    "We are looking for a skilled Python Developer to join our backend team. "
    "Responsibilities include writing and testing code, debugging programs, and integrating applications with third-party web services. "
    "Candidates should have experience with Django or Flask frameworks and a solid understanding of object-oriented programming. "
    "Familiarity with front-end technologies like JavaScript and HTML is a plus."
)

# 生成 prompt 並問「簡單的短答題」
prompt = format_prompt("short answer", "easy", context)

# 產生問題
inputs = tokenizer(prompt, return_tensors="pt")
outputs = model.generate(**inputs, max_length=150)

# 輸出結果
print("生成的面試問題：")
print(tokenizer.decode(outputs[0], skip_special_tokens=True))
