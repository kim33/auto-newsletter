import asyncio
import datetime
import os
import smtplib
from email.message import EmailMessage
from dotenv import load_dotenv

from mcp.client.session import ClientSession
from mcp.client.sse import sse_client
from mcp.client.stdio import stdio_client, StdioServerParameters
from anthropic import AsyncAnthropic

load_dotenv("/Users/kyuri/Desktop/email-me-agent/email_sum/.env")

APP_PW = os.getenv("APP_PW")
MY_EMAIL = os.getenv("MY_EMAIL")
TARGET_EMAIL = os.getenv("TARGET_EMAIL")
os.environ["ANTHROPIC_API_KEY"] = os.getenv("ANTHROPIC_API_KEY")

today = datetime.date.today()
last_week = today - datetime.timedelta(days=7)

client = AsyncAnthropic()
# --- EMAIL FUNCTION ---
def send_summary(summary_text: str):
    msg = EmailMessage()
    msg.set_content(summary_text)
    msg["Subject"] = f"Weekly Scientific Briefing: {today}"
    msg["From"] = "DailySummary<noreply@gmail.com"
    msg["To"] = TARGET_EMAIL

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(MY_EMAIL, APP_PW)
        smtp.send_message(msg)

    print("✅ Email sent!")


async def run():
    prompt = f"""
    You have access to a tool called `search_scholar`.

    Use it to find CRISPR research papers published after {last_week}.

    Then:
    - select the top 3
    - summarize them
    - explain why they matter

    Format as a professional briefing.
    """

    print("🚀 Connecting to MCP server...")

    server_params = StdioServerParameters(
        command="python3",
        args=["mcp_server.py"]
    )

    async with stdio_client(server_params) as streams:
        async with ClientSession(*streams) as session:

            await session.initialize()

            print("🧠 Fetching available tools...")

            # ✅ Get tools from MCP
            tools_response = await session.list_tools()

            tools = [{
                "name": tool.name,
                "description": tool.description,
                "input_schema": tool.inputSchema
            } for tool in tools_response.tools]

            messages = [
                {"role": "user", "content": prompt}
            ]

            print("🧠 Running agent loop...")

            final_text = []

            while True:
                response = await client.messages.create(
                    model="claude-sonnet-4-6",
                    max_tokens=2000,
                    messages=messages,
                    tools=tools
                )

                assistant_content = []

                tool_used = False

                for content in response.content:

                    if content.type == "text":
                        final_text.append(content.text)
                        assistant_content.append(content)

                    elif content.type == "tool_use":
                        tool_used = True

                        tool_name = content.name
                        tool_args = content.input

                        print(f"🔧 Calling tool: {tool_name}")

                        # ✅ Call MCP tool
                        result = await session.call_tool(tool_name, tool_args)

                        # Append assistant message (tool request)
                        messages.append({
                            "role": "assistant",
                            "content": assistant_content + [content]
                        })

                        # Append tool result
                        messages.append({
                            "role": "user",
                            "content": [{
                                "type": "tool_result",
                                "tool_use_id": content.id,
                                "content": result.content
                            }]
                        })

                        break  # go to next loop iteration

                if not tool_used:
                    break  # done

            summary = "\n".join(final_text)

            print("\n📄 Summary:\n")
            print(summary)

            if summary.strip():
                send_summary(summary)
            else:
                print("⚠️ Empty summary")


if __name__ == "__main__":
    asyncio.run(run())