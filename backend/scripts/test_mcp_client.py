
import asyncio
import os
import httpx

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


MCP_URL = "http://127.0.0.1:8000/mcp/"

ORDER_ID = "d6280314-5800-4b08-809b-886f207a25b0"


async def main():

    token = os.getenv("TWIGGY_TOKEN")

    if not token:
        raise RuntimeError("TWIGGY_TOKEN is missing.")

    async with httpx.AsyncClient(
        headers={
            "Authorization": f"Bearer {token}"
        },
        timeout=30.0
    ) as http_client:

        async with streamable_http_client(
            MCP_URL,
            http_client=http_client
        ) as (read_stream, write_stream):

            async with ClientSession(
                read_stream,
                write_stream
            ) as session:

                await session.initialize()

                # 1. TRACK ORDER
                print("\n--- TRACK ORDER ---")

                tracking = await session.call_tool(
                    "track_order",
                    {
                        "order_id": ORDER_ID
                    }
                )

                for item in tracking.content:
                    print(item.text)

                if tracking.is_error:
                    raise RuntimeError("Track order failed.")

                # 2. CANCEL ORDER
                print("\n--- CANCEL ORDER ---")

                cancellation = await session.call_tool(
                    "cancel_order",
                    {
                        "order_id": ORDER_ID
                    }
                )

                for item in cancellation.content:
                    print(item.text)

                if cancellation.is_error:
                    raise RuntimeError("Cancel order failed.")

                print("\nRemaining MCP tool tests completed.")


if __name__ == "__main__":
    asyncio.run(main())
