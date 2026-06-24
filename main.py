import json
import pandas as pd
import os
import requests

BASE_URL = "https://ask.chadgpt.ru"
API_KEY = "" #сюда добавить токен


def build_prompt(row):
    category = row.get('Category', 'Неизвестно')
    mitre = row.get('MitreID', 'Неизвестно')
    company = row.get('Company', 'Неизвестно')

    prompt = (
        f"Проанализируй данные о системном драйвере.\n\n"
        f"Категория: {category}\n"
        f"Техники MITRE: {mitre}\n"
        f"Компания/Издатель: {company}\n\n"
        f"Ответь строго в формате JSON с двумя полями:\n"
        f"1. 'risk_level': строка (high, medium или low, в зависимости от того, является ли драйвер вредоносным или просто уязвимым)\n"
        f"2. 'threat_summary': строка (краткое описание того, чем может быть опасен этот драйвер)"
    )
    return prompt


def ask_llm(row):
    prompt = build_prompt(row)
    try:
        resp = requests.post(
            f"{BASE_URL}/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": "gpt-5-mini",
                "messages": [
                    {"role": "system", "content": "Ты эксперт по кибербезопасности. Отвечай только в формате JSON."},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.3,
                "max_tokens": 1000,
            },
            timeout=60,
        )

        resp.raise_for_status()
        response_data = resp.json()
        content = response_data['choices'][0]['message']['content']

        try:
            parsed_content = json.loads(content)
            return parsed_content
        except json.JSONDecodeError:
            print("Нейросеть вернула невалидный JSON.")
            return {"risk_level": "error", "threat_summary": "Invalid JSON from LLM"}

    except Exception as e:
        print(f"Ошибка при обработке строки: {e}")
        return {"risk_level": "error", "threat_summary": str(e)}


def main():
    print("Чтение данных из drivers.csv...")
    try:
        df = pd.read_csv('drivers.csv')
    except FileNotFoundError:
        print("Файл drivers.csv не найден. Убедитесь, что он лежит в той же папке.")
        return

    df_sample = df.head(10).fillna('')
    results = []

    print("Запуск анализа через LLM...")
    for index, row in df_sample.iterrows():
        print(f"Обработка записи {index + 1}...")
        analysis = ask_llm(row)

        record = {
            "id": row.get("Id", index),
            "analysis": analysis
        }
        results.append(record)

    print("Сохранение результатов в output.json...")
    with open('output.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=4)

    print("Готово! Результаты сохранены.")


if __name__ == "__main__":
    main()