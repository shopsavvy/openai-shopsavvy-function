"""
Complete OpenAI function calling example with ShopSavvy tools.

Requires:
  SHOPSAVVY_API_KEY - Get one at shopsavvy.com/data
  OPENAI_API_KEY - Your OpenAI API key

Usage:
  pip install openai shopsavvy-sdk
  python examples/example_python.py
"""

import json
import os

from openai import OpenAI
from shopsavvy import ShopSavvyConfig, ShopSavvyDataAPI


def load_schemas():
    schemas = {}
    schema_dir = os.path.join(os.path.dirname(__file__), "..", "schemas")
    for filename in os.listdir(schema_dir):
        if filename.endswith(".json"):
            with open(os.path.join(schema_dir, filename)) as f:
                schema = json.load(f)
                schemas[schema["name"]] = schema
    return schemas


def handle_tool_call(api: ShopSavvyDataAPI, name: str, args: dict) -> str:
    """Execute a ShopSavvy tool call and return the result as JSON."""
    if name == "search_products":
        result = api.search_products(args["query"], limit=args.get("limit", 10))
        products = [
            {
                "title": p.title,
                "brand": getattr(p, "brand", None),
                "asin": getattr(p, "amazon", None),
                "shopsavvy_id": p.shopsavvy,
            }
            for p in result.data
        ]
        return json.dumps(products)

    elif name == "get_offers":
        result = api.get_current_offers(
            args["identifier"], retailer=args.get("retailer")
        )
        output = []
        for product in result.data:
            for offer in getattr(product, "offers", []):
                output.append(
                    {
                        "retailer": getattr(offer, "retailer", None),
                        "price": getattr(offer, "price", None),
                        "currency": getattr(offer, "currency", None),
                        "availability": getattr(offer, "availability", None),
                        "url": getattr(offer, "URL", None),
                    }
                )
        return json.dumps(output)

    elif name == "get_price_history":
        result = api.get_price_history(
            args["identifier"],
            args["start_date"],
            args["end_date"],
            retailer=args.get("retailer"),
        )
        return json.dumps(
            [
                {
                    "retailer": getattr(entry, "retailer", None),
                    "price_history": getattr(entry, "price_history", []),
                }
                for entry in result.data
            ],
            default=str,
        )

    elif name == "get_deals":
        result = api.get_deals(
            sort=args.get("sort"),
            limit=args.get("limit"),
            category=args.get("category"),
            retailer=args.get("retailer"),
        )
        deals = [
            {
                "title": d.title,
                "grade": f"{d.grade.letter}{d.grade.suffix or ''}",
                "price": d.pricing.current,
                "retailer": d.retailer.name,
                "url": d.url,
            }
            for d in result.deals
        ]
        return json.dumps(deals)

    return json.dumps({"error": f"Unknown function: {name}"})


def main():
    openai_client = OpenAI()
    api = ShopSavvyDataAPI(
        ShopSavvyConfig(api_key=os.environ["SHOPSAVVY_API_KEY"])
    )

    schemas = load_schemas()
    tools = [
        {"type": "function", "function": schema} for schema in schemas.values()
    ]

    messages = [
        {"role": "user", "content": "Find the best price for Sony WH-1000XM5 headphones"},
    ]

    print("User: Find the best price for Sony WH-1000XM5 headphones\n")

    # Loop to handle multiple tool calls
    while True:
        response = openai_client.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            tools=tools,
        )

        choice = response.choices[0]

        if choice.finish_reason == "stop":
            print(f"Assistant: {choice.message.content}")
            break

        if choice.message.tool_calls:
            messages.append(choice.message)

            for tool_call in choice.message.tool_calls:
                fn_name = tool_call.function.name
                fn_args = json.loads(tool_call.function.arguments)
                print(f"  [Tool call] {fn_name}({json.dumps(fn_args)})")

                result = handle_tool_call(api, fn_name, fn_args)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result,
                    }
                )
        else:
            print(f"Assistant: {choice.message.content}")
            break


if __name__ == "__main__":
    main()
