import os
import json
import re
import datetime
from typing import List, Dict, Any
import google.generativeai as genai
import openai
from dotenv import load_dotenv

load_dotenv()

# Configure APIs
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

class AIService:
    @staticmethod
    def get_client_type():
        if GEMINI_API_KEY:
            return "gemini"
        elif OPENAI_API_KEY:
            return "openai"
        return "mock"

    @classmethod
    def generate_study_plan(cls, exam_date: datetime.date, daily_hours: float, subjects: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Generates a structured daily and weekly study plan using AI.
        """
        today = datetime.date.today()
        days_remaining = (exam_date - today).days
        
        if days_remaining <= 0:
            days_remaining = 7  # Fallback to 1 week if exam date is in the past
            exam_date = today + datetime.timedelta(days=7)

        # Build prompt
        prompt = f"""
        You are an elite AI Study Planner. Create a structured study schedule to prepare for an exam on {exam_date}.
        Today's date is {today}.
        Days remaining: {days_remaining} days.
        Daily study hours available: {daily_hours} hours.
        Subjects to study with their difficulty levels and syllabus details:
        {json.dumps(subjects, indent=2)}

        Requirements:
        1. Distribute syllabus topics across the remaining {days_remaining} days. If specific syllabus topics are provided for a subject, schedule those exact topics/chapters so that the user covers their entire syllabus before the exam.
        2. Balance study load. Allocate more study time/sessions to higher difficulty subjects.
        3. Do not exceed the daily available hours ({daily_hours} hrs) in total tasks per day.
        4. For each day, provide a list of concrete topics/tasks to cover. Generate highly specific, actionable, and granular topics/tasks. Do NOT give vague or generic headers (e.g. 'Read Chapter 1' or 'Advanced Principles'). Instead, output detailed tasks like:
           - 'Definition, derivation, and theory of [Concept]'
           - 'Solve numerical problems on [Topic]'
           - 'Practice circuit diagrams, architectural waveforms, or block diagrams for [System]'
           - 'Draw comparison table between [Concept A] and [Concept B]'
        5. Return the response in strict JSON format.


        JSON structure:
        {{
          "weekly_summary": "A high-level 2-3 sentence overview of the study strategy and timeline.",
          "schedule": [
            {{
              "day_number": 1,
              "date": "YYYY-MM-DD",
              "tasks": [
                {{
                  "subject": "Subject Name",
                  "topic": "Topic Name",
                  "study_guide": "Actionable, concrete study instructions detailing exactly what needs to be studied (e.g. key definitions to memorize, specific equations/derivations to write, circuit/waveforms diagrams to draw, comparison tables to construct, and practice problems to solve).",
                  "estimated_hours": 1.5
                }}
              ]
            }}
          ]
        }}
        """

        client_type = cls.get_client_type()
        
        if client_type == "gemini":
            try:
                model = genai.GenerativeModel('gemini-2.5-flash', generation_config={"response_mime_type": "application/json"})
                response = model.generate_content(prompt)
                return json.loads(response.text)
            except Exception as e:
                print(f"Gemini planner error: {e}. Falling back to mock generator.")
                return cls._generate_mock_plan(exam_date, daily_hours, subjects, days_remaining)
                
        elif client_type == "openai":
            try:
                openai.api_key = OPENAI_API_KEY
                response = openai.chat.completions.create(
                    model="gpt-3.5-turbo",
                    response_format={"type": "json_object"},
                    messages=[
                        {"role": "system", "content": "You are a helpful assistant that generates study plans in JSON format."},
                        {"role": "user", "content": prompt}
                    ]
                )
                return json.loads(response.choices[0].message.content)
            except Exception as e:
                print(f"OpenAI planner error: {e}. Falling back to mock generator.")
                return cls._generate_mock_plan(exam_date, daily_hours, subjects, days_remaining)

        # Default fallback to mock
        return cls._generate_mock_plan(exam_date, daily_hours, subjects, days_remaining)

    @classmethod
    def solve_doubt(cls, doubt_message: str, chat_history: List[Dict[str, str]]) -> str:
        """
        Doubt solver chatbot endpoint. Provides beginner friendly, step-by-step explanations.
        """
        system_instruction = """
        You are a supportive, high-IQ academic tutor and AI doubt solver. 
        Your goal is to explain difficult topics in a beginner-friendly way.
        When a user asks a doubt, you should:
        1. Give a simple, intuitive explanation.
        2. Break down the solution or concepts into step-by-step points.
        3. If applicable, provide a simple example or analogy.
        Keep your tone encouraging, conversational, and direct.
        """

        client_type = cls.get_client_type()
        
        if client_type == "gemini":
            try:
                # Prepare history for Gemini API
                contents = []
                for msg in chat_history:
                    role = "user" if msg["role"] == "user" else "model"
                    contents.append({"role": role, "parts": [msg["message"]]})
                contents.append({"role": "user", "parts": [doubt_message]})
                
                model = genai.GenerativeModel('gemini-2.5-flash', system_instruction=system_instruction)
                response = model.generate_content(contents)
                return response.text
            except Exception as e:
                print(f"Gemini chat error: {e}. Falling back to mock chat.")
                return cls._generate_mock_doubt_reply(doubt_message)
                
        elif client_type == "openai":
            try:
                openai.api_key = OPENAI_API_KEY
                messages = [{"role": "system", "content": system_instruction}]
                for msg in chat_history:
                    role = "user" if msg["role"] == "user" else "assistant"
                    messages.append({"role": role, "content": msg["message"]})
                messages.append({"role": "user", "content": doubt_message})
                
                response = openai.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=messages
                )
                return response.choices[0].message.content
            except Exception as e:
                print(f"OpenAI chat error: {e}. Falling back to mock chat.")
                return cls._generate_mock_doubt_reply(doubt_message)

        return cls._generate_mock_doubt_reply(doubt_message)

    @classmethod
    def _generate_mock_plan(cls, exam_date: datetime.date, daily_hours: float, subjects: List[Dict[str, Any]], days_remaining: int) -> Dict[str, Any]:
        """
        Local fallback study planner that runs without API keys.
        """
        today = datetime.date.today()
        # Topics pool by subject difficulty
        topics_by_difficulty = {
            "High": [
                "Advanced Core Principles & Foundations",
                "Critical Problem-Solving Methods",
                "Deep Dive: Complex Case Studies",
                "Intensive Practice Session & Mock Questions",
                "Advanced Applications & Analysis",
                "Comprehensive Review of Tough Concepts"
            ],
            "Medium": [
                "Fundamental Core Theory & Definitions",
                "Intermediate Formulas & Standard Rules",
                "Practical Exercises & Step-by-Step Examples",
                "Mid-term Review & Common Pitfalls Analysis",
                "Applied Scenario Modeling"
            ],
            "Low": [
                "Introductory Terminology & Overview",
                "Basic Applications & Simple Scenarios",
                "Summary Review & Notes Reading"
            ]
        }

        # Build schedule list
        schedule = []
        subject_indices = {sub["name"]: 0 for sub in subjects}
        
        # We cap days to generate at 30 days to avoid huge outputs
        days_to_plan = min(days_remaining, 30)

        for d in range(1, days_to_plan + 1):
            current_date = today + datetime.timedelta(days=d)
            date_str = current_date.strftime("%Y-%m-%d")
            
            # Select subject for the day based on difficulty weight
            # High difficulty gets more weight, Low gets less
            selected_tasks = []
            
            # Simple scheduling algorithm: distribute hours among subjects
            remaining_hours = daily_hours
            
            # Allocate task
            for sub in subjects:
                name = sub["name"]
                diff = sub.get("difficulty", "Medium")
                
                # Assign task if we still have available hours
                if remaining_hours <= 0:
                    break
                    
                # High: 2h, Medium: 1.5h, Low: 1h
                task_hours = 2.0 if diff == "High" else (1.5 if diff == "Medium" else 1.0)
                task_hours = min(task_hours, remaining_hours)
                
                # Fetch a topic
                # Parse syllabus if available (support commas, newlines, semicolons)
                syllabus_str = sub.get("syllabus", "")
                raw_topics = re.split(r'[,;\n]', syllabus_str) if syllabus_str else []
                syllabus_topics = [t.strip() for t in raw_topics if t.strip()]
                
                idx = subject_indices[name]
                if syllabus_topics:
                    topic_base = syllabus_topics[idx % len(syllabus_topics)]
                else:
                    topics_list = topics_by_difficulty.get(diff, topics_by_difficulty["Medium"])
                    topic_base = topics_list[idx % len(topics_list)]
                
                # Apply action-oriented formatting for engineering standards
                action_idx = idx % 3
                if action_idx == 0:
                    topic_formatted = f"Definition, derivation, and core theory of {topic_base}"
                    study_guide_formatted = f"Guidelines: Read reference textbooks for core definitions of {topic_base}. Focus on proving derivations step-by-step, understanding the core physical or mathematical principles, and listing underlying assumptions."
                elif action_idx == 1:
                    topic_formatted = f"Solve numerical practice problems and analyze equations for {topic_base}"
                    study_guide_formatted = f"Guidelines: Pick standard exercise problems on {topic_base}. Solve at least 3-5 numerical problems, write out each calculation step, analyze governing equations, and verify unit consistency."
                else:
                    topic_formatted = f"Practice drawing block diagrams, circuit schematics, and waveforms for {topic_base}"
                    study_guide_formatted = f"Guidelines: Practice sketching neat, labeled circuit diagrams, system architectures, flowcharts, or timing waveforms for {topic_base}. Be sure to label all inputs, outputs, and intermediate states."
                    
                subject_indices[name] += 1
                
                selected_tasks.append({
                    "subject": name,
                    "topic": topic_formatted,
                    "study_guide": study_guide_formatted,
                    "estimated_hours": task_hours
                })
                remaining_hours -= task_hours

                
            # If no tasks were assigned (e.g. empty subjects), add a revision task
            if not selected_tasks:
                selected_tasks.append({
                    "subject": "General Study",
                    "topic": "Revision of previous notes and syllabus overview",
                    "estimated_hours": daily_hours
                })

            schedule.append({
                "day_number": d,
                "date": date_str,
                "tasks": selected_tasks
            })

        summary = f"Your study planner has been generated for {days_remaining} days. The plan allocates daily study blocks focusing heavily on high-difficulty subjects while maintaining constant progress across all areas."
        
        return {
            "weekly_summary": summary,
            "schedule": schedule
        }

    @classmethod
    def _generate_mock_doubt_reply(cls, doubt_message: str) -> str:
        """
        Local fallback doubt solver.
        """
        cleaned_msg = doubt_message.lower().strip()
        
        if "hello" in cleaned_msg or "hi" in cleaned_msg:
            return "Hello! I am your AI academic tutor. Ask me any doubt about your subjects, and I'll explain it step-by-step!"
            
        return f"""Thanks for asking! Since I am running in local test mode (no API key provided), here is a structured guide on how to approach your question: "**{doubt_message}**"

### 1. Core Concept Overview
To solve this, you must first understand the fundamental concept. Analyze:
* What are the given variables/conditions?
* What mathematical or logical models apply to this scenario?

### 2. Step-by-Step Solution Strategy
* **Step 1: Parse the Inputs.** Write down all knowns and unknowns.
* **Step 2: Apply the Formula/Algorithm.** Match the scenario with standard equations or logical rules.
* **Step 3: Solve and Simplify.** Perform step-by-step calculations, making sure units are consistent.
* **Step 4: Sanity Check.** Does the final value or conclusion make physical/theoretical sense?

### 3. Quick Tips
* For quick reference, check your uploaded notes in the PDF Intelligence module to see if this topic has corresponding examples.
* If you configure a `GEMINI_API_KEY` in the `.env` file, I can give you a precise, full-text explanation for this exact problem!"""
