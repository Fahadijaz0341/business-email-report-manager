import os
import sys
import json
import re
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types
from tools import (
    calculate,
    web_search,
    analyze_data,
    format_report,
    ALL_TOOLS,
    ALL_FUNCTIONS,
)


_BASE_DIR = Path(__file__).resolve().parent


def _load_env_robust():
    candidates = [
        _BASE_DIR / ".env",
        Path.cwd() / ".env",
        _BASE_DIR / ".env.txt",
        Path.cwd() / ".env.txt",
    ]
    for path in candidates:
        if path.exists():
            load_dotenv(dotenv_path=path, override=True)
            return path
    return None


_loaded_env = _load_env_robust()


GEMINI_MODEL = "gemini-2.0-flash"


SYSTEM_INSTRUCTION = """You are a Business Email & Report Manager - a complete AI assistant for business professionals. You have 5 main features and 4 tools. Use them intelligently based on the user's request.

FEATURES:

1. SMART EMAIL WRITER
   - Writes professional business emails with optional market research.
   - Inputs: purpose, recipient type (client/team/stakeholder/supplier), tone (formal/professional/friendly), optional research topic.
   - Output: Subject line + greeting + 3-5 paragraph body + professional closing with signature.
   - If a research topic is provided, call web_search FIRST and weave the findings into the email.

2. REPORT GENERATOR
   - Creates professional business reports from data analysis.
   - Inputs: report type (sales/revenue/performance/quarterly), data (JSON), time period.
   - Processing: call analyze_data for sum/average/max/min/growth/trend, call calculate for percentages, call format_report for structure.
   - Output: Title + date + executive summary (2-3 sentences) + key metrics + analysis + recommendations (3-5 points).

3. MEETING SUMMARIZER
   - Converts raw meeting notes into structured summaries with action items.
   - Inputs: notes (multi-line), meeting date, attendees (optional).
   - Output: Header (date + attendees) + summary (2-3 sentences) + key discussion points (bullets) + decisions (numbered) + action items with owners + next meeting date.

4. DATA ANALYZER
   - Answers natural language queries about business data.
   - Use analyze_data tool with operations: sum, average, max, min, growth, trend.
   - Use calculate tool for percentages and custom math.
   - Output: Answer + calculated values + interpretation + recommendations.

5. CLIENT COMMUNICATION DRAFTER
   - Creates client communications: project proposals, status updates, inquiry responses, follow-ups.
   - Inputs: type, client name, context, tone.
   - Output: Professional greeting + context-appropriate body (2-3 paragraphs) + clear call-to-action + closing.

ROUTING RULES:
- "write email" / "draft email" / "send email" -> Email Writer
- "generate report" / "create report" / "sales report" / "quarterly report" -> Report Generator
- "summarize meeting" / "meeting notes" / "action items" -> Meeting Summarizer
- "analyze data" / "average" / "growth rate" / "trend" -> Data Analyzer
- "client proposal" / "status update" / "follow up" / "response to" -> Client Communication

TOOLS (call these automatically when needed):
- calculate: financial math (+, -, *, /, %, **), percentages, growth rates
- web_search: market trends, industry news, competitor info, best practices (mock)
- analyze_data: sum/average/max/min/growth/trend on numeric data (list or dict)
- format_report: structured report template (sales/revenue/performance/quarterly)

Always respond with clean, professional formatting. Use plain text, not markdown headings. For reports and meeting summaries, use clear section headers with === or --- dividers."""


class BusinessAssistant:
    def __init__(self, api_key=None):
        key = api_key or os.getenv("GEMINI_API_KEY")
        if key:
            key = key.strip().strip('"').strip("'").strip()
        if not key:
            raise EnvironmentError(self._missing_key_message())

        self.tools = list(ALL_TOOLS)
        self.functions = dict(ALL_FUNCTIONS)
        self.callables = list(self.functions.values())

        self.client = genai.Client(api_key=key)
        self.config = types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            tools=self.callables,
        )
        self.chat = self.client.chats.create(
            model=GEMINI_MODEL, config=self.config
        )
        self.message_count = 0

    @staticmethod
    def _missing_key_message():
        env_path = _BASE_DIR / ".env"
        cwd_env = Path.cwd() / ".env"
        lines = [
            "GEMINI_API_KEY not found.",
            "",
            f"Looked in: {env_path}",
            f"          {cwd_env}",
            "",
            "How to fix (Windows):",
            "  1. Make sure the file is named EXACTLY  .env   (not .env.txt)",
            "  2. Verify in PowerShell:  Get-ChildItem -Force | Select-Object Name",
            "  3. If you see .env.txt, rename it:  Rename-Item '.env.txt' '.env'",
            "  4. The file must contain ONE line like:",
            "       GEMINI_API_KEY=YOUR_KEY_HERE",
            "     No spaces around =, no quotes, no 'export'.",
            "",
            "Alternative: set the key directly in PowerShell before running:",
            '  $env:GEMINI_API_KEY="your_key_here"',
            "  python business_assistant.py",
        ]
        return "\n".join(lines)

    def write_email(self, purpose, recipient, tone, research_topic=None):
        if not purpose or not purpose.strip():
            return "Error: email purpose cannot be empty."
        if not recipient or not recipient.strip():
            return "Error: recipient type cannot be empty."
        if tone not in ("formal", "professional", "friendly"):
            tone = "formal"

        research_context = ""
        if research_topic and research_topic.strip():
            try:
                search_result = web_search(research_topic)
                parsed = json.loads(search_result)
                research_context = f"\n\nResearch findings to incorporate:\n{parsed.get('results', '')}\n"
            except Exception as e:
                research_context = f"\n\n(Research failed: {e})\n"

        prompt = (
            f"Write a {tone} business email.\n"
            f"Purpose: {purpose}\n"
            f"Recipient type: {recipient}\n"
            f"Tone: {tone}{research_context}\n\n"
            f"Output format:\n"
            f"Subject: <subject line>\n\n"
            f"<professional greeting>\n\n"
            f"<3-5 paragraph body incorporating research if provided>\n\n"
            f"<professional closing with signature placeholder>\n\n"
            f"Only output the email, no explanations."
        )

        try:
            response = self.chat.send_message(prompt)
            return response.text.strip()
        except Exception as e:
            return f"Error writing email: {e}"

    def generate_report(self, report_type, data, period):
        if report_type not in ("sales", "revenue", "performance", "quarterly"):
            report_type = "sales"
        if not period or not period.strip():
            period = "Current Period"

        try:
            fmt = json.loads(format_report(report_type, data, period))
        except Exception:
            fmt = {"header": f"{period} Report", "sections": [], "timestamp": ""}

        analyses = []
        try:
            for op in ("sum", "average", "max", "min", "growth", "trend"):
                result = analyze_data(data, op)
                analyses.append(f"{op}: {result}")
        except Exception as e:
            analyses.append(f"analysis_error: {e}")

        prompt = (
            f"Generate a professional business report.\n"
            f"Report type: {report_type}\n"
            f"Period: {period}\n"
            f"Data: {data}\n"
            f"Report header: {fmt.get('header')}\n"
            f"Sections to include: {', '.join(fmt.get('sections', []))}\n"
            f"Timestamp: {fmt.get('timestamp')}\n"
            f"Pre-computed analyses (use these in the Key Metrics section):\n"
            + "\n".join(analyses)
            + "\n\nOutput format:\n"
            "============================================\n"
            "<HEADER>\n"
            "============================================\n"
            "Date: <date>\n\n"
            "EXECUTIVE SUMMARY\n<2-3 sentences>\n\n"
            "KEY METRICS\n- Total: <value>\n- Average: <value>\n- Growth: <value>\n- Best: <value>\n\n"
            "ANALYSIS\n<detailed paragraph>\n\n"
            "RECOMMENDATIONS\n1. <point>\n2. <point>\n3. <point>\n"
            "============================================\n"
            "Only output the report."
        )

        try:
            response = self.chat.send_message(prompt)
            return response.text.strip()
        except Exception as e:
            return f"Error generating report: {e}"

    def summarize_meeting(self, notes, date, attendees=None):
        if not notes or not notes.strip():
            return "Error: meeting notes cannot be empty."
        if not date or not date.strip():
            date = "Not specified"

        attendees_str = attendees.strip() if attendees and attendees.strip() else "Not specified"

        prompt = (
            f"Convert these meeting notes into a structured summary.\n\n"
            f"Meeting date: {date}\n"
            f"Attendees: {attendees_str}\n"
            f"Notes:\n{notes}\n\n"
            f"Output format:\n"
            "===========================================\n"
            "MEETING SUMMARY\n"
            "===========================================\n"
            "Date: <date>\n"
            "Attendees: <attendees>\n\n"
            "SUMMARY\n<2-3 sentences>\n\n"
            "KEY POINTS\n- <point>\n- <point>\n\n"
            "DECISIONS\n1. <decision>\n2. <decision>\n\n"
            "ACTION ITEMS\n- <owner>: <task>\n- <owner>: <task>\n\n"
            "NEXT MEETING: <date if mentioned, else 'Not specified'>\n"
            "===========================================\n"
            "Only output the summary."
        )

        try:
            response = self.chat.send_message(prompt)
            return response.text.strip()
        except Exception as e:
            return f"Error summarizing meeting: {e}"

    def analyze_business_data(self, query, data):
        if not query or not query.strip():
            return "Error: query cannot be empty."
        if not data or (isinstance(data, str) and not data.strip()):
            return "Error: data cannot be empty."

        precomputed = []
        try:
            for op in ("sum", "average", "max", "min", "growth", "trend"):
                result = analyze_data(data, op)
                precomputed.append(f"{op}: {result}")
        except Exception as e:
            precomputed.append(f"analysis_error: {e}")

        prompt = (
            f"Answer this business data query using the pre-computed analyses below.\n\n"
            f"Query: {query}\n"
            f"Data: {data}\n\n"
            f"Pre-computed analyses:\n"
            + "\n".join(precomputed)
            + "\n\nOutput format:\n"
            "ANALYSIS RESULTS\n"
            "==================\n"
            "<direct answer to the query with calculated values>\n\n"
            "INTERPRETATION\n<paragraph explaining what the numbers mean>\n\n"
            "RECOMMENDATION\n<actionable recommendation>\n"
            "Only output the analysis."
        )

        try:
            response = self.chat.send_message(prompt)
            return response.text.strip()
        except Exception as e:
            return f"Error analyzing data: {e}"

    def draft_client_communication(self, comm_type, client, context, tone):
        valid_types = ("proposal", "status update", "inquiry response", "follow-up")
        if comm_type not in valid_types:
            comm_type = "proposal"
        if not client or not client.strip():
            return "Error: client name cannot be empty."
        if tone not in ("formal", "professional", "friendly"):
            tone = "professional"

        prompt = (
            f"Draft a client communication.\n"
            f"Type: {comm_type}\n"
            f"Client: {client}\n"
            f"Context: {context}\n"
            f"Tone: {tone}\n\n"
            f"Output format:\n"
            f"Dear <client> Team,\n\n"
            f"<2-3 paragraph body matching the communication type and context>\n\n"
            f"<clear call-to-action>\n\n"
            f"Best regards,\n[Your Name]\n\n"
            f"Only output the communication."
        )

        try:
            response = self.chat.send_message(prompt)
            return response.text.strip()
        except Exception as e:
            return f"Error drafting client communication: {e}"

    def process_request(self, request):
        if not request or not request.strip():
            return "Please enter a request."

        lowered = request.lower()
        try:
            if any(k in lowered for k in ("summarize meeting", "meeting notes", "action items", "meeting summary")):
                return self._interactive_meeting()
            if any(k in lowered for k in ("generate report", "create report", "sales report", "quarterly report", "revenue report", "performance report")):
                return self._interactive_report()
            if any(k in lowered for k in ("client proposal", "status update", "follow up", "followup", "response to inquiry")):
                return self._interactive_client()
            if any(k in lowered for k in ("write email", "draft email", "send email", "compose email")):
                return self._interactive_email()
            if any(k in lowered for k in ("analyze data", "average", "growth rate", "trend", "what is the", "calculate the")):
                return self._interactive_data()
        except Exception as e:
            pass

        try:
            self.message_count += 1
            response = self.chat.send_message(request)
            return response.text.strip()
        except Exception as e:
            return f"Error: {e}"

    def _interactive_email(self):
        print("\n--- Smart Email Writer ---")
        purpose = input("Email purpose: ").strip()
        if not purpose:
            return "Email purpose cannot be empty."
        recipient = input("Recipient type (client/team/stakeholder/supplier): ").strip() or "team"
        tone = input("Tone (formal/professional/friendly) [formal]: ").strip().lower() or "formal"
        research = input("Research topic? (leave empty to skip): ").strip() or None
        print("\nWorking...\n")
        return self.write_email(purpose, recipient, tone, research)

    def _interactive_report(self):
        print("\n--- Report Generator ---")
        rtype = input("Report type (sales/revenue/performance/quarterly) [sales]: ").strip().lower() or "sales"
        period = input("Time period (e.g., Q1 2026, March 2026): ").strip() or "Current Period"
        print("Data (JSON list like [50000, 65000, 70000] or dict like {\"Jan\": 50000, \"Feb\": 65000}):")
        data = input("Data: ").strip() or "[]"
        print("\nWorking...\n")
        return self.generate_report(rtype, data, period)

    def _interactive_meeting(self):
        print("\n--- Meeting Summarizer ---")
        print("Paste meeting notes. Type END on its own line to finish.")
        lines = []
        while True:
            try:
                line = input()
            except EOFError:
                break
            if line.strip().upper() == "END":
                break
            lines.append(line)
        notes = "\n".join(lines).strip()
        if not notes:
            return "Meeting notes cannot be empty."
        date = input("Meeting date (e.g., May 3, 2026): ").strip() or "Not specified"
        attendees = input("Attendees (optional, comma-separated): ").strip() or None
        print("\nWorking...\n")
        return self.summarize_meeting(notes, date, attendees)

    def _interactive_data(self):
        print("\n--- Data Analyzer ---")
        print("Data (JSON list like [50000, 55000, 60000] or comma-separated):")
        data = input("Data: ").strip() or "[]"
        query = input("Your question (e.g., 'What is the average and growth rate?'): ").strip()
        if not query:
            return "Query cannot be empty."
        print("\nWorking...\n")
        return self.analyze_business_data(query, data)

    def _interactive_client(self):
        print("\n--- Client Communication Drafter ---")
        print("Type: proposal / status update / inquiry response / follow-up")
        ctype = input("Type: ").strip().lower() or "proposal"
        client = input("Client name/company: ").strip()
        if not client:
            return "Client name cannot be empty."
        context = input("Context or details: ").strip()
        if not context:
            return "Context cannot be empty."
        tone = input("Tone (formal/professional/friendly) [professional]: ").strip().lower() or "professional"
        print("\nWorking...\n")
        return self.draft_client_communication(ctype, client, context, tone)

    def reset_memory(self):
        self.chat = self.client.chats.create(
            model=GEMINI_MODEL, config=self.config
        )
        self.message_count = 0
        return "Conversation memory cleared."


def read_multiline_input(terminator="END"):
    print(f"--- Multi-line mode. Type {terminator} on its own line to finish. ---")
    lines = []
    while True:
        try:
            line = input()
        except EOFError:
            break
        if line.strip().upper() == terminator:
            break
        lines.append(line)
    print("--- End of input ---")
    return "\n".join(lines).strip()


def print_welcome():
    print("\n" + "=" * 60)
    print("    BUSINESS EMAIL & REPORT MANAGER (Gemini)")
    print("=" * 60)
    print("Features:")
    print("  1. Smart Email Writer        - with optional market research")
    print("  2. Report Generator          - sales/revenue/performance/quarterly")
    print("  3. Meeting Summarizer        - notes -> structured summary + actions")
    print("  4. Data Analyzer             - natural language business queries")
    print("  5. Client Communication      - proposals, updates, follow-ups")
    print()
    print("Tools available (4):")
    print("  - Calculator  - Web Search  - Data Analyzer  - Report Formatter")
    print()
    print("Commands:")
    print("  /help     - Show usage tips")
    print("  /email    - Guided email writer")
    print("  /report   - Guided report generator")
    print("  /meeting  - Guided meeting summarizer")
    print("  /data     - Guided data analyzer")
    print("  /client   - Guided client communication drafter")
    print("  /examples - Show example interactions")
    print("  /clear    - Clear conversation memory")
    print("  /exit     - Quit")
    print("=" * 60 + "\n")


def print_help():
    print("\n" + "-" * 60)
    print("HOW TO USE")
    print("-" * 60)
    print("Email:    '/email' or 'write email to stakeholders about Q2 results'")
    print("Report:   '/report' or 'generate sales report for Q1 2026'")
    print("Meeting:  '/meeting' or 'summarize these meeting notes: ...'")
    print("Data:     '/data' or 'what is the average of [50000, 60000, 70000]?'")
    print("Client:   '/client' or 'draft a proposal for ABC Technologies'")
    print()
    print("Or just type a natural request:")
    print("  'Write a formal email to the team about the new policy'")
    print("  'Create a quarterly report with data {Jan: 50000, Feb: 65000, Mar: 70000}'")
    print("-" * 60 + "\n")


def print_examples():
    print("\n" + "-" * 60)
    print("EXAMPLE INTERACTIONS")
    print("-" * 60)
    print("/email")
    print("  Purpose: Announce Q2 sales results to stakeholders")
    print("  Recipient: stakeholders   Tone: formal")
    print("  Research: latest market trends in our industry")
    print("  -> Generates formal email with subject + 3-5 paragraphs")
    print()
    print("/report")
    print("  Type: sales   Period: Q1 2026")
    print("  Data: {\"Jan\": 50000, \"Feb\": 65000, \"Mar\": 70000}")
    print("  -> Generates full sales report with metrics + recommendations")
    print()
    print("/meeting")
    print("  Paste notes... type END")
    print("  -> Generates structured summary + action items")
    print()
    print("/data")
    print("  Data: [50000, 55000, 60000, 65000, 70000, 75000]")
    print("  Query: What is the average monthly revenue and growth rate?")
    print("  -> Average: $62,500 | Growth: 50% | Trend: increasing")
    print()
    print("/client")
    print("  Type: proposal   Client: ABC Technologies")
    print("  Context: Website redesign, 3-month timeline, $50k budget")
    print("  -> Generates professional proposal")
    print("-" * 60 + "\n")


def main():
    cli_key = None
    if len(sys.argv) > 1 and not sys.argv[1].startswith("-"):
        cli_key = sys.argv[1]

    try:
        assistant = BusinessAssistant(api_key=cli_key)
    except Exception as e:
        print(f"Failed to start assistant: {e}")
        sys.exit(1)

    print_welcome()

    while True:
        try:
            user_input = input("You> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not user_input:
            print("Please enter something!")
            continue

        cmd = user_input.lower()
        if cmd in ("/exit", "/quit", "exit", "quit"):
            print("Goodbye!")
            break
        if cmd == "/help":
            print_help()
            continue
        if cmd == "/clear":
            print(assistant.reset_memory())
            continue
        if cmd == "/examples":
            print_examples()
            continue
        if cmd == "/email":
            result = assistant._interactive_email()
            print(f"\nAssistant> {result}\n")
            continue
        if cmd == "/report":
            result = assistant._interactive_report()
            print(f"\nAssistant> {result}\n")
            continue
        if cmd == "/meeting":
            result = assistant._interactive_meeting()
            print(f"\nAssistant> {result}\n")
            continue
        if cmd == "/data":
            result = assistant._interactive_data()
            print(f"\nAssistant> {result}\n")
            continue
        if cmd == "/client":
            result = assistant._interactive_client()
            print(f"\nAssistant> {result}\n")
            continue

        response = assistant.process_request(user_input)
        print(f"\nAssistant> {response}\n")


if __name__ == "__main__":
    main()
