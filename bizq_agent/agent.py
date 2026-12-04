import os

from .sub_agents.sql_agent import sql_agent

# BIZQ_ARCHITECTURE=multi  -> 3-agent pipeline
# anything else (default)  -> single SQL agent
ARCHITECTURE = os.getenv("BIZQ_ARCHITECTURE", "single").lower()

if ARCHITECTURE == "multi":
    from .multi_agent import pipeline_agent

    root_agent = pipeline_agent
else:
    root_agent = sql_agent