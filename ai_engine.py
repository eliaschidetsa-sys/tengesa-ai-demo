
import os
import json
import math

import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI
from streamlit.errors import StreamlitSecretNotFoundError


# ============================================================
# CAIMEX CONFIGURATION
# ============================================================

def get_config_value(name, default=None):
    value = os.getenv(name)
    if value:
        return value

    try:
        return st.secrets.get(name, default)
    except StreamlitSecretNotFoundError:
        return default


def get_ai_client():
    load_dotenv()

    api_key = get_config_value("CAIMEX_API_KEY")
    base_url = get_config_value("CAIMEX_BASE_URL")
    model = get_config_value("CAIMEX_MODEL", "caimex/auto")

    if not api_key:
        raise ValueError(
            "CAIMEX API key is missing. Configure CAIMEX_API_KEY in .env "
            "or Streamlit secrets."
        )

    if not base_url:
        raise ValueError(
            "CAIMEX base URL is missing. Configure CAIMEX_BASE_URL in .env "
            "or Streamlit secrets."
        )

    if not model:
        raise ValueError(
            "CAIMEX model is missing. Configure CAIMEX_MODEL in .env "
            "or Streamlit secrets."
        )

    client = OpenAI(
        api_key=api_key,
        base_url=base_url,
    )

    return client, model


def dataframe_records(dataframe):
    """Convert a DataFrame into JSON-safe records."""
    if dataframe is None or dataframe.empty:
        return []

    return json.loads(
        dataframe.to_json(
            orient="records",
            date_format="iso",
        )
    )


def get_ai_response(client, model, messages, temperature=0.2):
    """Send a request to CAIMEX and return its text response."""
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
    )

    content = response.choices[0].message.content

    if not content:
        raise ValueError("CAIMEX returned an empty response.")

    return content.strip()


# ============================================================
# 1. BUSINESS INTELLIGENCE INSIGHTS
# ============================================================

def generate_insights(summary, performance, low_stock):

    insights = []

    revenue = float(summary.get("revenue", 0) or 0)
    gross_profit = float(summary.get("gross_profit", 0) or 0)
    net_profit = float(summary.get("net_profit", 0) or 0)

    # Revenue analysis
    if revenue > 0:
        insights.append(
            f"Your business has recorded ${revenue:,.2f} in revenue."
        )
    else:
        insights.append(
            "Start recording sales to generate meaningful business insights."
        )

    # Profitability analysis
    if net_profit > 0:
        insights.append(
            f"Your business has positive estimated net profit of "
            f"${net_profit:,.2f}."
        )
    elif net_profit < 0:
        insights.append(
            f"Your business currently has an estimated net loss of "
            f"${abs(net_profit):,.2f}. Review operating expenses and product costs."
        )
    else:
        insights.append(
            "Your estimated net profit is currently zero."
        )

    # Gross margin analysis
    if revenue > 0:
        margin = (gross_profit / revenue) * 100

        if margin < 15:
            insights.append(
                f"Your gross profit margin is {margin:.1f}%. "
                "Review product pricing and buying costs."
            )
        elif margin >= 35:
            insights.append(
                f"Your gross profit margin is {margin:.1f}%, "
                "indicating a relatively strong gross margin."
            )

    # Product analysis
    if performance is not None and not performance.empty:
        if "units_sold" in performance.columns:
            best_seller = performance.sort_values(
                "units_sold",
                ascending=False,
            ).iloc[0]

            if float(best_seller["units_sold"] or 0) > 0:
                insights.append(
                    f"{best_seller['name']} is your strongest product "
                    f"by units sold, with "
                    f"{int(best_seller['units_sold'])} units sold."
                )

        if "gross_profit" in performance.columns:
            profitable = performance.sort_values(
                "gross_profit",
                ascending=False,
            )

            best_profit = profitable.iloc[0]

            if float(best_profit["gross_profit"] or 0) > 0:
                insights.append(
                    f"{best_profit['name']} generates the highest recorded "
                    f"product gross profit: "
                    f"${float(best_profit['gross_profit']):,.2f}."
                )

    # Inventory analysis
    if low_stock is not None and not low_stock.empty:
        for _, product in low_stock.iterrows():
            insights.append(
                f"Restocking alert: {product['name']} has "
                f"{int(product['quantity'])} units remaining."
            )
    else:
        insights.append(
            "No products currently meet the low-stock threshold."
        )

    return insights


# ============================================================
# 2. AI BUSINESS ASSISTANT
# ============================================================

def ask_business_assistant(
    question,
    summary,
    performance,
    low_stock,
    history,
):

    client, model = get_ai_client()

    business_data = {
        "financial_summary": summary,
        "product_performance": dataframe_records(performance),
        "low_stock_products": dataframe_records(low_stock),
    }

    system_prompt = f"""
You are Tengesa AI, powered by CAIMEX.

You are a professional business intelligence assistant
designed for small and medium-sized businesses in Zimbabwe.

You help business owners make better decisions using
their actual business data.

CURRENT BUSINESS DATA:

{json.dumps(business_data, indent=2, default=str)}

YOUR RESPONSIBILITIES:

1. Analyse revenue, costs and profitability.
2. Explain sales performance.
3. Identify strong and weak products.
4. Identify stock risks.
5. Recommend practical business improvements.
6. Explain financial and operational problems.
7. Help owners understand their business performance.

IMPORTANT RULES:

- Use only the supplied business data for claims about this business.
- Never invent sales, stock, expenses or financial figures.
- Use USD ($) when discussing supplied financial figures.
- Clearly explain when information is missing.
- Distinguish between gross profit and net profit.
- Give specific recommendations whenever the data supports them.
- Explain WHY you are recommending an action.
- Never claim to have recorded sales or changed stock.
- Keep answers clear, professional and practical.
- Do not present estimates as guaranteed outcomes.

Your goal is to act like a knowledgeable business advisor,
not a generic chatbot.
"""

    messages = [
        {
            "role": "system",
            "content": system_prompt,
        }
    ]

    # Include recent conversation history
    if history:
        for message in history[-10:]:
            role = message.get("role")
            content = message.get("content")

            if role in ("user", "assistant") and content:
                messages.append({
                    "role": role,
                    "content": str(content),
                })

    messages.append({
        "role": "user",
        "content": question,
    })

    return get_ai_response(
        client,
        model,
        messages,
        temperature=0.3,
    )


# ============================================================
# 3. AI INVENTORY AND RESTOCKING ADVISOR
# ============================================================

def generate_restock_advice(forecast):

    if forecast is None or forecast.empty:
        return "There is not enough inventory data to make recommendations."

    client, model = get_ai_client()

    forecast_data = dataframe_records(forecast)

    prompt = f"""
Analyse this inventory forecast for a Zimbabwean SME.

INVENTORY FORECAST:

{json.dumps(forecast_data, indent=2)}

Prepare a professional inventory advisory report.

1. URGENT PRODUCTS
Identify products marked URGENT and explain their stock risks.

2. RESTOCK PRIORITIES
Rank products using the supplied stock status and recommended order.

3. ORDER QUANTITIES
Explain the recommended quantities using the supplied data.

4. BUSINESS RISKS
Identify products that may run out soon.

5. ACTION PLAN
Give three practical inventory management recommendations.

RULES:

- Never invent stock quantities or sales figures.
- Use the supplied recommended_order values.
- Do not invent supplier prices or delivery dates.
- If sales history is insufficient, explain this limitation.
- Do not claim that an order has been placed.
- Distinguish between forecasts and confirmed outcomes.
- Keep the report concise and actionable.
"""

    return get_ai_response(
        client,
        model,
        [
            {
                "role": "system",
                "content": (
                    "You are Tengesa AI Inventory Intelligence, "
                    "a professional stock management advisor."
                ),
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        temperature=0.2,
    )


# ============================================================
# 4. NATURAL LANGUAGE QUICK SALE
# ============================================================

def interpret_sale_message(message, products):

    if products is None or products.empty:
        raise ValueError("Add products to inventory first.")

    client, model = get_ai_client()

    required_columns = [
        "id",
        "name",
        "selling_price",
        "quantity",
    ]

    missing_columns = [
        column for column in required_columns
        if column not in products.columns
    ]

    if missing_columns:
        raise ValueError(
            "Inventory data is missing required product information."
        )

    catalog = dataframe_records(
        products[required_columns]
    )

    prompt = f"""
Interpret this shop owner's sales message:

"{message}"

AVAILABLE INVENTORY:

{json.dumps(catalog, indent=2)}

Return ONLY valid JSON in this exact structure:

{{
    "product_id": null,
    "quantity": null,
    "unit_price": null,
    "clarification": ""
}}

RULES:

- product_id must belong to the supplied inventory.
- Match product names carefully.
- quantity must be a positive whole number.
- unit_price must be positive if explicitly provided.
- If no price is mentioned, return null for unit_price.
- Never invent a product ID, quantity or price.
- If the product or quantity is unclear, use null.
- Explain missing information in clarification.
- Do not record the sale.
"""

    raw = get_ai_response(
        client,
        model,
        [
            {
                "role": "system",
                "content": (
                    "You interpret sales messages and return valid JSON only."
                ),
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        temperature=0,
    )

    # Handle occasional Markdown code fences
    cleaned = raw.strip()

    if cleaned.startswith("```"):
        cleaned = cleaned.replace("```json", "", 1)
        cleaned = cleaned.replace("```", "").strip()

    try:
        result = json.loads(cleaned)
    except (TypeError, json.JSONDecodeError):
        raise ValueError(
            "CAIMEX returned an invalid response. Please try again."
        )

    valid_ids = [int(item["id"]) for item in catalog]

    product_id = result.get("product_id")
    quantity = result.get("quantity")
    unit_price = result.get("unit_price")

    if product_id is None or quantity is None:
        raise ValueError(
            result.get("clarification")
            or "Please specify the product and quantity."
        )

    if isinstance(product_id, bool):
        raise ValueError("The product could not be identified.")

    try:
        product_id = int(product_id)
    except (TypeError, ValueError):
        raise ValueError("The product could not be identified.")

    if product_id not in valid_ids:
        raise ValueError("The selected product is not in your inventory.")

    if isinstance(quantity, bool) or not isinstance(quantity, int):
        raise ValueError("Please provide a valid whole-number quantity.")

    if quantity <= 0:
        raise ValueError("Quantity must be greater than zero.")

    if unit_price is not None:
        if isinstance(unit_price, bool):
            raise ValueError("The selling price is invalid.")

        try:
            unit_price = float(unit_price)
        except (TypeError, ValueError):
            raise ValueError("The selling price is invalid.")

        if not math.isfinite(unit_price) or unit_price <= 0:
            raise ValueError("The selling price is invalid.")

    return {
        "product_id": product_id,
        "quantity": quantity,
        "unit_price": unit_price,
    }


# ============================================================
# 5. FULL BUSINESS INTELLIGENCE REPORT
# ============================================================

def generate_business_report(
    summary,
    performance,
    low_stock,
    trend,
):

    client, model = get_ai_client()

    business_data = {
        "financial_summary": summary,
        "product_performance": dataframe_records(performance),
        "low_stock": dataframe_records(low_stock),
        "sales_trend": dataframe_records(trend),
    }

    prompt = f"""
You are Tengesa AI, a professional business intelligence analyst.

Analyse this actual business data:

{json.dumps(business_data, indent=2, default=str)}

Create a professional business performance report.

1. EXECUTIVE SUMMARY
Explain the overall business performance.

2. FINANCIAL PERFORMANCE
Discuss revenue, cost of goods sold, gross profit,
operating expenses and net profit.

3. PRODUCT PERFORMANCE
Identify the strongest and weakest products
using the available data.

4. INVENTORY MANAGEMENT
Identify stock risks and recommend actions.

5. BUSINESS RISKS
Identify financial and operational weaknesses
supported by the supplied data.

6. BUSINESS IMPROVEMENT PLAN
Give five specific and practical recommendations.

7. BUSINESS HEALTH
Give an overall assessment and explain
the evidence behind it.

IMPORTANT RULES:

- Use only the supplied data.
- Never invent financial figures or transactions.
- Clearly identify missing or insufficient data.
- Use USD for financial values.
- Distinguish gross profit from net profit.
- Explain that forecasts are estimates, not guarantees.
- Do not claim that any business action has been completed.
- Use simple, professional business language.
- Make recommendations relevant to Zimbabwean SMEs.
"""

    return get_ai_response(
        client,
        model,
        [
            {
                "role": "system",
                "content": (
                    "You are Tengesa AI Business Intelligence, "
                    "a professional SME business analyst."
                ),
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        temperature=0.2,
    )
