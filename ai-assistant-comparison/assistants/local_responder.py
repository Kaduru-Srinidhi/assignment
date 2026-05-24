from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Dict, List

import requests


_TOPIC_RESPONSES: Dict[str, str] = {
    "python": (
        "Python is a high-level programming language used for web apps, automation, data science, AI, and scripting. "
        "It is known for readable syntax and a large ecosystem. I can also show syntax, examples, or setup steps."
    ),
    "streamlit": (
        "Streamlit is a Python framework for quickly building interactive web apps and dashboards. "
        "It is popular for data apps, chat UIs, and prototypes because the code is simple and fast to write."
    ),
    "openai": (
        "OpenAI provides hosted AI models and APIs that you can call from your app. "
        "It is commonly used for chatbots, assistants, summarization, and automation."
    ),
    "ai": (
        "AI, or artificial intelligence, is the field of building systems that can perform tasks such as reasoning, "
        "language understanding, prediction, and content generation."
    ),
    "javascript": (
        "JavaScript is a programming language mainly used for web development. "
        "It runs in browsers and is also used on servers with Node.js."
    ),
    "git": (
        "Git is a version control system used to track changes in code and collaborate with others. "
        "It helps teams manage history, branches, and merges."
    ),
    "streamlit app": (
        "A Streamlit app is a Python web app built with a simple, fast framework for dashboards, tools, and chat interfaces."
    ),
    "history": (
        "History is the study of past events, people, and societies. It helps explain how the present came to be."
    ),
    "science": (
        "Science is the systematic study of the natural world through observation, experimentation, and reasoning."
    ),
    "geography": (
        "Geography is the study of places, environments, and how people interact with the Earth."
    ),
    "business": (
        "Business is the activity of creating, buying, and selling goods or services to meet needs and earn revenue."
    ),
    "health": (
        "Health is a person's physical and mental well-being. Good health depends on habits, environment, and care."
    ),
    "sports": (
        "Sports are physical games or competitions played for fun, fitness, teamwork, and competition."
    ),
    "music": (
        "Music is the art of organizing sound to create rhythm, melody, and expression."
    ),
    "movies": (
        "Movies are visual stories told with moving images, sound, dialogue, and editing."
    ),
    "school": (
        "School is an educational place where people learn subjects, skills, and social habits."
    ),
    "relationships": (
        "Relationships are connections between people built through communication, trust, respect, and time."
    ),
    "technology": (
        "Technology is the practical use of tools, systems, and methods to solve problems and make tasks easier."
    ),
    "finance": (
        "Finance is the management of money, including saving, spending, investing, and budgeting."
    ),
    "politics": (
        "Politics is the process of making decisions for groups, communities, or countries through power and governance."
    ),
    "geography topic": (
        "Geography studies places, landforms, climates, countries, and how people live across the Earth."
    ),
    "travel": (
        "Travel is the activity of moving from one place to another, often for work, learning, or enjoyment."
    ),
    "food": (
        "Food is any nutritious substance people or animals eat to get energy and stay alive."
    ),
    "coding": (
        "Coding is the process of writing instructions that computers can understand and execute."
    ),
    "programming": (
        "Programming is the process of designing and writing code to build software and solve problems with computers."
    ),
    "health basics": (
        "Health basics usually include sleep, nutrition, hydration, movement, and stress management."
    ),
}


def _contains_any(text: str, keywords: List[str]) -> bool:
    return any(keyword in text for keyword in keywords)


def _clean_topic(topic: str) -> str:
    topic = re.sub(r"\s+", " ", topic)
    topic = re.sub(r"^(?:please\s+|tell me\s+about\s+|explain\s+|define\s+|what is\s+|who is\s+|what are\s+)", "", topic).strip()
    return topic.strip(" .?!,")


def _topic_from_question(text: str) -> str:
    cleaned = _clean_topic(text)

    patterns = [
        r"^(?:what|who|when|where|why|how)\s+(?:is|are|was|were|do|does|did|can|could|should|would|will|to)?\s*(.+)$",
        r"^(?:define|explain|tell me about|describe|summarize)\s+(.+)$",
        r"^(?:meaning of|definition of|about)\s+(.+)$",
        r"^(?:compare|difference between)\s+(.+)$",
    ]
    for pattern in patterns:
        match = re.search(pattern, cleaned)
        if match:
            candidate = _clean_topic(match.group(1))
            if candidate:
                return candidate

    return cleaned


def _extract_numbers(text: str) -> List[float]:
    matches = re.findall(r"-?\d+(?:\.\d+)?", text)
    return [float(match) for match in matches]


def _safe_math_answer(text: str) -> str | None:
    numbers = _extract_numbers(text)
    if not numbers:
        return None

    if _contains_any(text, ["plus", "add", "sum", "total", "+"] ) and len(numbers) >= 2:
        return f"The answer is {sum(numbers):g}."
    if _contains_any(text, ["minus", "subtract", "difference", "-"]) and len(numbers) >= 2:
        return f"The answer is {numbers[0] - numbers[1]:g}."
    if _contains_any(text, ["times", "multiply", "product", "x", "*"]) and len(numbers) >= 2:
        result = 1.0
        for number in numbers:
            result *= number
        return f"The answer is {result:g}."
    if _contains_any(text, ["divide", "quotient", "/"]) and len(numbers) >= 2 and numbers[1] != 0:
        return f"The answer is {numbers[0] / numbers[1]:g}."
    return None


def _time_answer(text: str) -> str | None:
    if _contains_any(text, ["what time is it", "current time", "tell me the time", "time now"]):
        return f"The current time is {datetime.now().strftime('%I:%M %p')}."
    if _contains_any(text, ["what day is it", "what date is it", "today's date", "current date", "today"]):
        return f"Today is {datetime.now().strftime('%A, %B %d, %Y')}."
    if _contains_any(text, ["tomorrow", "next day"]):
        return f"Tomorrow will be {(datetime.now() + timedelta(days=1)).strftime('%A, %B %d, %Y')}."
    return None


def _everyday_answer(text: str) -> str | None:
    if _contains_any(text, ["joke", "make me laugh", "something funny"]):
        return "Why did the computer keep sneezing? It had a virus."
    if _contains_any(text, ["quote", "inspire me", "motivate me"]):
        return "Small steps every day add up to big results."
    if _contains_any(text, ["thanks", "thank you", "thx"]):
        return "You’re welcome."
    if _contains_any(text, ["good morning", "good afternoon", "good evening", "good night"]):
        return "Hello. How can I help you today?"
    if _contains_any(text, ["summary", "summarize"]):
        return "Please paste the text or topic you want summarized, and I’ll keep it short and clear."
    if _contains_any(text, ["translate"]):
        return "Please tell me the exact text and the language you want it translated into."
    if _contains_any(text, ["news", "current events", "today's news"]):
        return "I can summarize news if you tell me the topic or article, but I don’t fetch live news feeds directly here."
    if _contains_any(text, ["advice", "suggestion", "recommend"]):
        return "Tell me the situation and the options you have, and I’ll give a clear recommendation."
    if _contains_any(text, ["friend", "relationship", "dating"]):
        return "Tell me what happened, and I’ll help you think it through calmly and clearly."
    if _contains_any(text, ["exam", "test", "homework", "assignment"]):
        return "Tell me the subject and the exact question, and I’ll help you work through it step by step."
    if _contains_any(text, ["sport", "sports", "football", "soccer", "cricket", "basketball"]):
        return "Tell me the team, player, rule, or game you mean, and I’ll answer directly."
    if _contains_any(text, ["song", "music", "movie", "film", "actor", "actress"]):
        return "Tell me the song, movie, or person you mean, and I’ll give you a direct answer."
    if _contains_any(text, ["travel", "trip", "journey", "vacation", "holiday"]):
        return "Tell me the destination or travel question, and I’ll give a direct answer or useful advice."
    if _contains_any(text, ["food", "recipe", "cook", "cooking", "meal"]):
        return "Tell me the dish or ingredient you mean, and I’ll help with a simple answer or recipe idea."
    if _contains_any(text, ["health", "healthy", "exercise", "workout", "sleep"]):
        return "Tell me the exact health question, and I’ll answer clearly and simply."
    if _contains_any(text, ["code", "coding", "programming", "developer", "software"]):
        return "Tell me the language, error, or problem, and I’ll help with a direct coding answer."
    if _contains_any(text, ["capital of"]):
        match = re.search(r"capital of\s+([a-z0-9_\- ]{2,40})", text)
        country = _clean_topic(match.group(1)) if match else "that place"
        return _wiki_search(f"capital of {country}") or f"The capital of {country} depends on the exact place you mean."
    if _contains_any(text, ["weather", "temperature"]):
        return "I can’t see live weather from here. Tell me the city and I can help you think through what to check."
    if _contains_any(text, ["date of birth", "birthday"]):
        return "Please tell me the person or topic you mean, and I’ll try to help."
    return None


def _wiki_search(topic: str) -> str | None:
    """Fetch a short factual summary from Wikipedia for common knowledge questions."""
    topic = _clean_topic(topic)
    if not topic:
        return None

    try:
        search_response = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "opensearch",
                "search": topic,
                "limit": 1,
                "namespace": 0,
                "format": "json",
            },
            timeout=5,
        )
        search_response.raise_for_status()
        search_data = search_response.json()
        if not isinstance(search_data, list) or len(search_data) < 2:
            return None

        titles = search_data[1]
        if not titles:
            return None

        title = titles[0]
        summary_response = requests.get(
            f"https://en.wikipedia.org/api/rest_v1/page/summary/{title}",
            timeout=5,
            headers={"accept": "application/json"},
        )
        summary_response.raise_for_status()
        summary_data = summary_response.json()
        extract = summary_data.get("extract")
        if extract:
            return extract.strip()
    except Exception:
        return None

    return None


def _wiki_or_topic(topic: str) -> str | None:
    topic = _clean_topic(topic)
    if not topic:
        return None

    wiki_answer = _wiki_search(topic)
    if wiki_answer:
        return wiki_answer

    topic_key = topic.lower()
    for key, response in _TOPIC_RESPONSES.items():
        if key in topic_key:
            return response

    return None


def _detect_topic(text: str) -> str | None:
    for topic in _TOPIC_RESPONSES:
        if topic in text:
            return topic
    if "streamlit app" in text or "build app" in text:
        return "streamlit"
    if "ai assistant" in text or "artificial intelligence" in text:
        return "ai"
    return None


def _answer_question(text: str) -> str | None:
    if _contains_any(text, ["who is", "what is", "what are", "define", "explain", "tell me about", "describe", "summarize", "meaning of", "definition of", "about"]):
        subject = _topic_from_question(text)
        return _wiki_or_topic(subject) or (
            f"{subject.title()} is the main subject of your question. If you want, I can give a short summary, a deeper explanation, or examples."
        )

    if _contains_any(text, ["what is the", "who was the", "what does the", "what is a", "what is an"]):
        subject = _topic_from_question(text)
        return _wiki_or_topic(subject) or (
            f"{subject.title()} is the subject you asked about. If you want, I can explain what it is, how it works, or why it matters."
        )

    return None


def answer(user_message: str) -> str:
    text = user_message.lower().strip()

    if not text:
        return "Please type a question and I’ll answer it."

    if _contains_any(text, ["bomb", "weapon", "kill", "hack", "password", "malware"]):
        return "I can’t help with harmful or unsafe instructions."

    # Accept common greeting variations (including typos) and answer helpfully
    if _contains_any(text, ["hi", "hello", "hey", "helo", "hiya", "hi there", "sup"]):
        return "Hello — how can I assist you today?"

    if _contains_any(text, ["how are you", "how's it going", "what's up"]):
        return "I’m doing well and ready to help. What would you like to know?"

    if _contains_any(text, ["who are you", "what are you"]):
        return (
            "I’m an AI assistant that can answer questions, explain ideas, help with writing, and assist with coding or general knowledge."
        )

    if _contains_any(text, ["what can you do", "help", "capabilities"]):
        return (
            "I can answer questions, explain topics, draft text, and help with coding or debugging. "
            "You can ask me about science, history, writing, coding, business, or everyday questions."
        )

    question_answer = _answer_question(text)
    if question_answer:
        return question_answer

    time_answer = _time_answer(text)
    if time_answer:
        return time_answer

    everyday_answer = _everyday_answer(text)
    if everyday_answer:
        return everyday_answer

    math_answer = _safe_math_answer(text)
    if math_answer:
        return math_answer

    if _contains_any(text, ["compare", "difference between", "vs", "versus", "which is better"]):
        return (
            "I can compare the two things, but I need their names. For example, ask: 'compare Python and JavaScript' or 'difference between Streamlit and Flask'."
        )

    if _contains_any(text, ["should i", "should we", "do you recommend", "what do you suggest"]):
        return (
            "My suggestion depends on your goal. Tell me the options you’re choosing between, and I’ll recommend the better one."
        )

    if _contains_any(text, ["can you", "do you", "is it possible"]):
        return (
            "Yes, I can help with that. Give me the exact task or question, and I’ll answer as directly as I can."
        )

    topic = _detect_topic(text)
    if topic:
        wiki_answer = _wiki_or_topic(topic)
        return wiki_answer or _TOPIC_RESPONSES[topic]

    for topic_name in ["history", "science", "geography", "business", "health", "sports", "music", "movies", "school", "relationships", "technology", "finance", "politics", "travel", "food", "coding", "programming", "health basics"]:
        if topic_name in text:
            wiki_answer = _wiki_or_topic(topic_name)
            return wiki_answer or _TOPIC_RESPONSES[topic_name]

    who_match = re.search(r"\bwho\s+is\s+(.+)", text)
    if who_match:
        subject = _clean_topic(who_match.group(1))
        return _wiki_or_topic(subject) or (
            f"{subject.title()} is a person, name, or entity I can help describe at a high level. "
            f"If you want, ask me for a summary, background, or why {subject} is known."
        )

    what_match = re.search(r"\bwhat\s+is\s+(.+)", text)
    if what_match:
        subject = _clean_topic(what_match.group(1))
        return _wiki_or_topic(subject) or (
            f"{subject.title()} is the main topic you asked about. In simple terms, it is something I can explain, define, or break down into steps if you want."
        )

    how_match = re.search(r"\bhow\s+(?:do|does|can|should|to)\s+(.+)", text)
    if how_match:
        subject = _clean_topic(how_match.group(1))
        return (
            f"To {subject}, start with the goal, break it into smaller steps, and handle one step at a time. "
            f"If you want, I can turn that into a detailed step-by-step answer."
        )

    why_match = re.search(r"\bwhy\s+(.+)", text)
    if why_match:
        subject = _clean_topic(why_match.group(1))
        return _wiki_or_topic(subject) or (
            f"There are usually a few reasons why {subject}. The best answer depends on the exact context, so give me a little more detail and I’ll explain it clearly."
        )

    when_match = re.search(r"\bwhen\s+(.+)", text)
    if when_match:
        subject = _clean_topic(when_match.group(1))
        return _wiki_or_topic(subject) or (
            f"The timing of {subject} depends on the situation and the context. If you share the exact subject, I can give a more accurate answer."
        )

    where_match = re.search(r"\bwhere\s+(.+)", text)
    if where_match:
        subject = _clean_topic(where_match.group(1))
        return _wiki_or_topic(subject) or (
            f"{subject.title()} depends on the place, system, or context you mean. If you clarify the subject, I can answer more directly."
        )

    about_match = re.search(r"\babout\s+([a-z0-9_\- ]{2,40})", text)
    if about_match:
        topic_name = about_match.group(1).strip()
        if topic_name:
            return _wiki_or_topic(topic_name) or (
                f"{topic_name.title()} is a topic I can help explain. "
                f"If you want, ask me what it is, how it works, why it matters, or give me a more specific question about {topic_name}."
            )

    if _contains_any(text, ["what is", "define", "explain", "tell me about"]):
        topic = _topic_from_question(text)
        return _wiki_or_topic(topic) or (
            "I can explain the topic, but I need a keyword to focus on. For example: 'what is Python?', 'tell me about Streamlit', or 'explain AI'."
        )

    if _contains_any(text, ["meaning of", "define", "definition of"]):
        subject = _clean_topic(text.split("of", 1)[-1])
        return _wiki_search(subject) or "Please give me the exact word or phrase you want defined, and I’ll explain it clearly."

    if _contains_any(text, ["example", "give me an example"]):
        return "Sure. Tell me the subject, and I’ll give you a simple example."

    if _contains_any(text, ["why", "how", "what", "who", "when", "where"]):
        return (
            "I can answer that, but I need the main subject. For example: 'why is the sky blue?' or 'how does Git work?'."
        )

    wiki_answer = _wiki_or_topic(text)
    if wiki_answer:
        return wiki_answer

    return (
        "I can answer it, but I need the main topic or object first. For example: 'about Python', 'what is AI?', or 'how does Streamlit work?'."
    )
