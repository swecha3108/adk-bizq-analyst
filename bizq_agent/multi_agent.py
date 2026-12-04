from google.adk.agents import SequentialAgent

from .sub_agents.query_agent import sql_query_agent
from .sub_agents.report_agent import report_agent
from .sub_agents.retrieval_agent import retrieval_agent

pipeline_agent = SequentialAgent(
    name="bizq_pipeline",
    description="Answers business questions about the thelook e-commerce "
                "data: look up definitions, run SQL, then report.",
    sub_agents=[retrieval_agent, sql_query_agent, report_agent],
)