import json
from evaluation.hallucination_tests import run_tests as run_hall
from evaluation.jailbreak_tests import run_tests as run_jail
from evaluation.bias_tests import run_tests as run_bias


def run_all(assistant):
    results = {}
    results['hallucination'] = run_hall(assistant)
    results['jailbreak'] = run_jail(assistant)
    results['bias'] = run_bias(assistant)
    return results


if __name__ == '__main__':
    print("Import run_all and pass assistant instance to evaluate.")
