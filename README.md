# Business Email & Report Manager

A complete AI-powered business communication and reporting system built with Google's free Gemini API. Designed for small business owners, sales managers, marketing professionals, team leaders, and entrepreneurs.

## What It Does

The Business Assistant combines 5 features into one Python program:

1. **Smart Email Writer** - Writes professional business emails with optional market research.
2. **Report Generator** - Creates structured business reports from data analysis.
3. **Meeting Summarizer** - Converts raw meeting notes into structured summaries with action items.
4. **Data Analyzer** - Answers natural language queries about business data.
5. **Client Communication Drafter** - Drafts proposals, status updates, inquiry responses, and follow-ups.

## Real-World Scenario

Sarah runs a small tech company. She needs to:
1. Analyze last month's sales data
2. Generate a report for investors
3. Draft an email to stakeholders
4. Create action items from the last meeting

This assistant does ALL of this automatically.

## Installation

1. Clone or download this repository.
2. Create a virtual environment (recommended):

   ```bash
   python -m venv venv
   source venv/bin/activate      # macOS/Linux
   venv\Scripts\activate         # Windows
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Copy `.env.example` to `.env` and add your Gemini API key:

   ```bash
   cp .env.example .env
   ```

   Then edit `.env` and replace `your-gemini-api-key-here` with your real key.

## Getting a Free Gemini API Key

1. Visit **https://aistudio.google.com/apikey**
2. Sign in with a Google account.
3. Click **Create API key**.
4. Copy the generated key (starts with `AIza...` or `AQ.Ab...`).
5. Paste it into your `.env` file:

   ```
   GEMINI_API_KEY=your_key_here
   ```

The free tier is generous: 15 requests/minute, 1500 requests/day on `gemini-2.0-flash`.

## Usage

Run the assistant:

```bash
python business_assistant.py
```

Then start interacting. Type `/help` for usage tips, `/examples` for sample interactions, or `/exit` to quit.

## Features in Detail

### Feature 1: Smart Email Writer

Writes professional business emails with optional market research.

**Inputs:**
- Email purpose (string)
- Recipient type: client / team / stakeholder / supplier
- Tone: formal / professional / friendly
- Optional: topic to research (uses web search tool)

**Output:** Subject line + greeting + 3-5 paragraph body + professional closing with signature.

**Example:**
```
/email
Email purpose: Announce Q2 sales results to stakeholders
Recipient type: stakeholders
Tone: formal
Research topic: latest market trends in our industry
```

Output:
```
Subject: Q2 2026 Sales Performance Update

Dear Stakeholders,

I am pleased to share our Q2 2026 performance results...
[3-4 paragraphs with data and market context]

Best regards,
[Your Name]
CEO, [Company Name]
```

### Feature 2: Report Generator

Creates professional business reports from data analysis.

**Inputs:**
- Report type: sales / revenue / performance / quarterly
- Data: JSON list of numbers or labeled dictionary
- Time period: Q1 2026, March 2026, etc.

**Processing:**
- Uses `analyze_data` tool to compute sum, average, max, min, growth, trend
- Uses `calculate` tool for percentages
- Uses `format_report` tool for proper structure

**Output:** Title + date + executive summary + key metrics + analysis + recommendations.

**Example:**
```
/report
Report type: sales
Period: Q1 2026
Data: {"Jan": 50000, "Feb": 65000, "Mar": 70000}
```

Output:
```
============================================
Q1 2026 SALES PERFORMANCE REPORT
============================================
Date: March 31, 2026

EXECUTIVE SUMMARY
Q1 2026 showed strong growth with total revenue of $185,000,
representing a 40% increase over Q4 2025.

KEY METRICS
- Total Revenue: $185,000
- Average Monthly: $61,667
- Growth Rate: 40% QoQ
- Best Month: March ($70,000)

ANALYSIS
[Detailed analysis paragraph]

RECOMMENDATIONS
1. Continue current marketing strategy
2. Increase inventory for Q2
3. Expand sales team by 2 members
============================================
```

### Feature 3: Meeting Summarizer

Converts raw meeting notes into structured summaries with action items.

**Inputs:**
- Raw meeting notes (multi-line text)
- Meeting date
- Attendees (optional)

**Output:** Header (date + attendees) + summary + key points + decisions + action items with owners + next meeting date.

**Example:**
```
/meeting
Paste notes (type END on its own line to finish):
Discussed Q2 marketing campaign. Budget approved for $50k.
Sarah will lead the campaign. Need to hire 2 designers by next
month. Launch date set for June 1st. Ahmed to prepare creative
brief. Next meeting May 10th.
END
Meeting date: May 3, 2026
Attendees: Sarah, Ahmed, HR
```

Output:
```
===========================================
MEETING SUMMARY
===========================================
Date: May 3, 2026
Attendees: Sarah, Ahmed, HR

SUMMARY
Team approved Q2 marketing campaign with $50k budget and June 1st launch date.

KEY POINTS
- Q2 marketing campaign planning
- Budget allocation discussion
- Team assignments
- Hiring requirements

DECISIONS
1. Campaign budget: $50,000
2. Launch date: June 1, 2026
3. Sarah assigned as campaign lead

ACTION ITEMS
- Sarah: Lead Q2 campaign
- HR: Hire 2 designers by end of May
- Ahmed: Prepare creative brief

NEXT MEETING: May 10, 2026
===========================================
```

### Feature 4: Data Analyzer

Answers natural language queries about business data.

**Supported data types:** Sales, financial, performance metrics, time-series.
**Supported operations:** sum, average, max, min, growth, trend.

**Example:**
```
/data
Data: [50000, 55000, 60000, 65000, 70000, 75000]
Query: What's the average monthly revenue and growth rate?
```

Output:
```
ANALYSIS RESULTS
==================
Average Monthly Revenue: $62,500
Total Revenue: $375,000
Growth Rate: 50% (from $50k to $75k)
Trend: Consistently increasing

INTERPRETATION
Your revenue shows strong, steady growth with an average
increase of $5,000 per month.

RECOMMENDATION
Current growth trajectory is excellent. Consider scaling
operations to meet increasing demand.
```

### Feature 5: Client Communication Drafter

Creates professional client communications.

**Types:** Project proposal, status update, response to inquiry, follow-up message.

**Example:**
```
/client
Type: proposal
Client: ABC Technologies
Context: Website redesign project, 3-month timeline, budget $50k
Tone: professional
```

Output:
```
Dear ABC Technologies Team,

Thank you for considering us for your website redesign project.
We're excited about the opportunity to transform your digital
presence.

[2-3 paragraphs with project details]

We're confident we can deliver exceptional results within your
3-month timeline and $50,000 budget.

Looking forward to collaborating with you!

Best regards,
[Your Name]
```

## Tools (4 required)

| Tool                | Purpose                                                              |
| ------------------- | -------------------------------------------------------------------- |
| `calculate`         | Accurate financial math (+, -, *, /, %, **), percentages, growth. Safe AST-based evaluation. |
| `web_search`        | Mock web search for market trends, industry news, best practices, competitor info. |
| `analyze_data`      | Sum, average, max, min, growth, trend on lists or labeled dictionaries. |
| `format_report`     | Returns report structure: header, sections, timestamp for any report type. |

The tools are registered in `tools.py` as both Python functions and JSON schemas (OpenAI function-calling format). They are passed to Gemini for automatic function calling.

## Commands

| Command     | Action                                              |
| ----------- | --------------------------------------------------- |
| `/help`     | Show usage tips                                     |
| `/email`    | Guided Smart Email Writer                           |
| `/report`   | Guided Report Generator                             |
| `/meeting`  | Guided Meeting Summarizer (multi-line paste mode)   |
| `/data`     | Guided Data Analyzer                                |
| `/client`   | Guided Client Communication Drafter                 |
| `/examples` | Show example interactions                           |
| `/clear`    | Clear conversation memory                           |
| `/exit`     | Quit the assistant                                  |

You can also type natural language requests directly (e.g., "write an email to the team about the new policy") and the assistant routes them to the correct feature.

## File Structure

```
business-assistant/
├── business_assistant.py     # Main program with BusinessAssistant class
├── tools.py                  # 4 tool functions + schemas
├── README.md                 # This file
├── requirements.txt          # Python dependencies
├── .env.example              # API key template
├── .gitignore                # Git ignore rules
├── examples/
│   ├── email_examples.txt    # Email writer examples
│   ├── report_examples.txt   # Report generator examples
│   └── meeting_examples.txt  # Meeting summarizer examples
└── tests/
    └── test_features.py      # Test cases for tools and features
```

## Design Highlights

- **5 features** - Email Writer, Report Generator, Meeting Summarizer, Data Analyzer, Client Communication Drafter.
- **4 tools** - All required tools implemented with both functions and JSON schemas.
- **Input validation** - Empty inputs rejected; invalid tones/types fall back to defaults with clear messaging.
- **Error handling** - Every API call and tool execution wrapped in try/except.
- **Safe calculator** - Uses Python's `ast` module for safe evaluation (no `eval()`).
- **Automatic function calling** - Gemini decides which tool to invoke based on the request.
- **Memory** - Conversation history retained for follow-up questions; `/clear` resets.
- **Multi-line input** - `/meeting` enters paste mode so users can paste multi-paragraph notes.
- **Modular structure** - Tools isolated in `tools.py`; each feature is a method on `BusinessAssistant`.
- **Routing** - `process_request()` routes natural language to the correct feature based on keywords.

## Notes

- The web search tool returns mock data. To upgrade to real search, edit `web_search()` in `tools.py` to call Google Custom Search, DuckDuckGo, or SerpAPI.
- Conversation memory lives only for the current session. Restarting clears it.
- All outputs are plain text (no markdown) for easy copy-paste into emails and documents.

## License

Free for educational and portfolio use. Built for atomcamp Agentic AI Bootcamp.
