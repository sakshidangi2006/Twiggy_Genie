
import asyncio
import os
import httpx

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

MCP_URL = "http://127.0.0.1:8000/mcp/"


async def main():
    token = os.getenv("TWIGGY_TOKEN")

    if not token:
        raise RuntimeError("TWIGGY_TOKEN is missing.")

    async with httpx.AsyncClient(
        headers={"Authorization": f"Bearer {token}"},
        timeout=30.0,
    ) as http_client:

        async with streamable_http_client(
            MCP_URL,
            http_client=http_client,
        ) as (read_stream, write_stream):

            async with ClientSession(
                read_stream,
                write_stream,
            ) as session:

                await session.initialize()

                print("\nTesting peanut allergen protection...")
                print("Dish: Lemon Rice (Regular)")
                print("Restaurant: Chaat Hub 1")

                result = await session.call_tool(
                    "add_to_cart",
                    {
                        "restaurant_id": "R001",
                        "dish_id": "D0010",
                        "quantity": 1,
                    },
                )

                print("\nTool error:", result.is_error)

                for item in result.content:
                    if hasattr(item, "text"):
                        print(item.text)

                if result.is_error:
                    print("\nPASS: Allergen guardrail rejected the dish.")
                else:
                    print("\nFAIL: Dish was added despite the peanut allergen.")


if __name__ == "__main__":
    asyncio.run(main())
