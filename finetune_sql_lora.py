"""
Domain Adaptation Script: Fine-tuning Open-Source LLMs for Enterprise Text-to-SQL
and Data Reconciliation using 4-bit QLoRA and Hugging Face PEFT.
(Designed to run on a free Google Colab T4 GPU or AWS SageMaker GPU instance).
"""

import torch
from datasets import Dataset
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, TrainingArguments
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training, TaskType
from trl import SFTTrainer

MODEL_ID = "Qwen/Qwen2.5-Coder-7B-Instruct"

TRAINING_DATA = [
    {
        "instruction": "Find rows present in ORDERS_SOURCE but missing in ORDERS_WAREHOUSE using ORDER_ID.",
        "output": "SELECT s.* FROM ORDERS_SOURCE s LEFT JOIN ORDERS_WAREHOUSE w ON s.ORDER_ID = w.ORDER_ID WHERE w.ORDER_ID IS NULL;"
    },
    {
        "instruction": "Calculate revenue variance between ORDERS_SOURCE and ORDERS_WAREHOUSE for matching ORDER_IDs.",
        "output": "SELECT s.ORDER_ID, s.ORDER_AMOUNT AS source_amt, w.ORDER_AMOUNT AS wh_amt, (s.ORDER_AMOUNT - w.ORDER_AMOUNT) AS variance FROM ORDERS_SOURCE s JOIN ORDERS_WAREHOUSE w ON s.ORDER_ID = w.ORDER_ID WHERE s.ORDER_AMOUNT <> w.ORDER_AMOUNT;"
    }
]

def format_prompt(example):
    return f"### Instruction:\nWrite a read-only SQL query for: {example['instruction']}\n\n### Response:\n{example['output']}"

def train_qlora_adapter():
    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_use_double_quant=True,
    )

    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
    tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID,
        quantization_config=bnb_config,
        device_map="auto",
    )
    model = prepare_model_for_kbit_training(model)

    lora_config = LoraConfig(
        r=16,
        lora_alpha=32,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        lora_dropout=0.05,
        bias="none",
        task_type=TaskType.CAUSAL_LM,
    )

    model = get_peft_model(model, lora_config)
    model.print_trainable_parameters()

    dataset = Dataset.from_list([{"text": format_prompt(row)} for row in TRAINING_DATA])

    training_args = TrainingArguments(
        output_dir="./lora_sql_adapter",
        per_device_train_batch_size=2,
        gradient_accumulation_steps=4,
        num_train_epochs=3,
        learning_rate=2e-4,
        bf16=True,
        logging_steps=5,
        save_strategy="epoch",
    )

    trainer = SFTTrainer(
        model=model,
        train_dataset=dataset,
        dataset_text_field="text",
        max_seq_length=512,
        args=training_args,
    )

    trainer.train()
    model.save_pretrained("./lora_sql_adapter")
    print("QLoRA SQL adapter saved successfully!")

if __name__ == "__main__":
    train_qlora_adapter()
