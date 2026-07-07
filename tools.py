import json
import ast
import operator
from datetime import datetime


_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _safe_eval(node):
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)):
            return node.value
        raise ValueError("Unsupported constant")
    if isinstance(node, ast.BinOp):
        return _OPERATORS[type(node.op)](
            _safe_eval(node.left), _safe_eval(node.right)
        )
    if isinstance(node, ast.UnaryOp):
        return _OPERATORS[type(node.op)](_safe_eval(node.operand))
    raise ValueError("Unsupported expression")


def calculate(expression):
    try:
        tree = ast.parse(str(expression), mode="eval")
        result = _safe_eval(tree.body)
        return json.dumps({"result": result})
    except Exception as e:
        return json.dumps({"error": str(e)})


def web_search(query):
    mock_results = {
        "market trends": "Tech sector showing 15% growth in Q1 2026; AI and cloud services leading the expansion.",
        "industry news": "AI adoption increasing across all sectors; enterprise spending up 22% year-over-year.",
        "best practices": "Email best practices: personalization, clear CTAs, mobile optimization, concise subject lines.",
        "competitor": "Main competitors expanding to new markets; 3 new entrants in Q1 2026.",
        "marketing": "Digital marketing budgets shifting toward video content and influencer partnerships in 2026.",
        "sales": "B2B sales cycles shortening by 18%; consultative selling outperforming transactional approaches.",
        "technology": "Emerging tech trends 2026: AI agents, edge computing, quantum-safe cryptography, sustainable IT.",
        "finance": "Interest rates stabilizing; Q2 2026 forecast shows improved capital expenditure environment.",
        "hr": "Talent retention top priority for 2026; hybrid work models becoming standard across industries.",
        "supply chain": "Global supply chains stabilizing post-2025; nearshoring trend continues to accelerate.",
    }
    lower = query.lower()
    for keyword, val in mock_results.items():
        if keyword in lower:
            return json.dumps({"results": val})
    generic = f"Information about '{query}': Industry analysis indicates steady growth and evolving market dynamics."
    return json.dumps({"results": generic})


def analyze_data(data_string, operation):
    try:
        if isinstance(data_string, (list, dict)):
            data = data_string
        else:
            cleaned = data_string.strip()
            if cleaned.startswith("{"):
                data = json.loads(cleaned)
            elif cleaned.startswith("["):
                data = json.loads(cleaned)
            else:
                parts = [p.strip() for p in cleaned.split(",") if p.strip()]
                data = []
                for p in parts:
                    try:
                        data.append(float(p))
                    except ValueError:
                        pass

        if isinstance(data, list):
            values = [float(x) for x in data]
            labels = None
        elif isinstance(data, dict):
            labels = list(data.keys())
            values = [float(v) for v in data.values()]
        else:
            return json.dumps({"error": "Invalid data format"})

        if not values:
            return json.dumps({"error": "No valid numbers found"})

        if operation == "sum":
            result = sum(values)
        elif operation == "average":
            result = sum(values) / len(values)
        elif operation == "max":
            result = max(values)
            if labels:
                idx = values.index(result)
                result = {"value": result, "label": labels[idx]}
        elif operation == "min":
            result = min(values)
            if labels:
                idx = values.index(result)
                result = {"value": result, "label": labels[idx]}
        elif operation == "growth":
            if len(values) >= 2:
                first, last = values[0], values[-1]
                if first != 0:
                    pct = ((last - first) / abs(first)) * 100
                else:
                    pct = 0.0
                result = {
                    "first": first,
                    "last": last,
                    "absolute_change": last - first,
                    "growth_percent": pct,
                }
            else:
                return json.dumps({"error": "Need at least 2 data points for growth"})
        elif operation == "trend":
            if len(values) >= 2:
                increasing = all(values[i] <= values[i + 1] for i in range(len(values) - 1))
                decreasing = all(values[i] >= values[i + 1] for i in range(len(values) - 1))
                if increasing:
                    trend = "increasing"
                elif decreasing:
                    trend = "decreasing"
                else:
                    trend = "fluctuating"
                result = {"trend": trend, "data_points": len(values)}
            else:
                return json.dumps({"error": "Need at least 2 data points for trend"})
        else:
            return json.dumps({"error": f"Unknown operation: {operation}"})

        return json.dumps({"result": result, "count": len(values)}, default=str)
    except Exception as e:
        return json.dumps({"error": str(e)})


def format_report(report_type, data, period):
    template = {
        "sales": {
            "sections": ["Executive Summary", "Key Metrics", "Analysis", "Recommendations"],
            "header": f"{period} Sales Performance Report",
        },
        "revenue": {
            "sections": ["Executive Summary", "Revenue Breakdown", "Analysis", "Recommendations"],
            "header": f"{period} Revenue Report",
        },
        "performance": {
            "sections": ["Overview", "Performance Highlights", "KPIs", "Action Items"],
            "header": f"{period} Performance Report",
        },
        "quarterly": {
            "sections": ["Overview", "Financial Highlights", "Operational Updates", "Next Steps"],
            "header": f"{period} Quarterly Report",
        },
    }
    report_template = template.get(report_type, template["sales"])
    return json.dumps({
        "header": report_template["header"],
        "sections": report_template["sections"],
        "timestamp": datetime.now().strftime("%B %d, %Y"),
        "report_type": report_type,
        "period": period,
    })


calculator_tool = {
    "type": "function",
    "function": {
        "name": "calculate",
        "description": "Calculate financial metrics, percentages, growth rates. Supports +, -, *, /, %, **, parentheses.",
        "parameters": {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "Math expression like '50000 * 0.15' or '(75000 - 50000) / 50000 * 100'"
                }
            },
            "required": ["expression"]
        }
    }
}

web_search_tool = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": "Research market trends, industry news, competitor info, and best practices for business decisions.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query like 'market trends', 'industry news', 'competitor analysis'"
                }
            },
            "required": ["query"]
        }
    }
}

data_analyzer_tool = {
    "type": "function",
    "function": {
        "name": "analyze_data",
        "description": "Analyze business data (sales, revenue, metrics). Supports sum, average, max, min, growth, trend operations on lists or labeled dictionaries.",
        "parameters": {
            "type": "object",
            "properties": {
                "data_string": {
                    "type": "string",
                    "description": "JSON list like '[50000, 65000, 70000]' or JSON dict like '{\"Jan\": 50000, \"Feb\": 65000}' or comma-separated '50000, 65000, 70000'"
                },
                "operation": {
                    "type": "string",
                    "enum": ["sum", "average", "max", "min", "growth", "trend"],
                    "description": "Analysis operation to perform"
                }
            },
            "required": ["data_string", "operation"]
        }
    }
}

report_formatter_tool = {
    "type": "function",
    "function": {
        "name": "format_report",
        "description": "Format business report with proper structure: header, sections, and timestamp. Report types: sales, revenue, performance, quarterly.",
        "parameters": {
            "type": "object",
            "properties": {
                "report_type": {
                    "type": "string",
                    "enum": ["sales", "revenue", "performance", "quarterly"],
                    "description": "Type of business report"
                },
                "data": {
                    "type": "string",
                    "description": "Data summary or notes for the report"
                },
                "period": {
                    "type": "string",
                    "description": "Time period like 'Q1 2026', 'March 2026', 'Annual 2026'"
                }
            },
            "required": ["report_type", "data", "period"]
        }
    }
}

ALL_TOOLS = [calculator_tool, web_search_tool, data_analyzer_tool, report_formatter_tool]
ALL_FUNCTIONS = {
    "calculate": calculate,
    "web_search": web_search,
    "analyze_data": analyze_data,
    "format_report": format_report,
}
