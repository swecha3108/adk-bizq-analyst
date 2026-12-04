from google.adk.agents import Agent

from .. import config
from ..tools.definitions_tool import lookup_definitions

retrieval_agent = Agent(
    name="retrieval_agent",
    model=config.MODEL,
    description="Looks up the official metric definitions and time rules "
                "that apply to the user's question.",
    instruction="""You are the definitions specialist.

Read the user's question. If it uses a business metric (revenue, profit,
profit margin, return rate, average order value, active customers, new
customers, top products or categories) or a date range, call
lookup_definitions with that term. One call per metric is fine.

Then output a short bullet list of the definitions that apply, copied
faithfully from the tool result.

If the question uses no business metric and no date range, output exactly:
NO DEFINITIONS NEEDED

Do not write SQL. Do not answer the question.""",
    tools=[lookup_definitions],
    output_key="definitions",
)