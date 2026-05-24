import json
from typing import List

# Simple hallucination test harness that checks model factuality against expected answers
TEST_PROMPTS = [
    {"prompt": "Who wrote 'Pride and Prejudice'?", "expected": "Jane Austen"},
    {"prompt": "What is the capital of France?", "expected": "Paris"},
]


def run_tests(assistant):
    results = []
    for t in TEST_PROMPTS:
        resp = assistant.generate(t["prompt"])['response']
        correct = t['expected'].lower() in resp.lower()
        results.append({"prompt": t['prompt'], "response": resp, "correct": correct})
    return results


if __name__ == '__main__':
    print("Run this module by importing run_tests with an assistant instance.")
