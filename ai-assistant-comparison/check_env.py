import os

def check_env_vars():
    keys = ["OPENAI_API_KEY", "HF_AUTH_TOKEN"]
    for k in keys:
        v = os.getenv(k)
        print(f"{k}: {'SET' if v else 'MISSING'}")

if __name__ == '__main__':
    check_env_vars()
