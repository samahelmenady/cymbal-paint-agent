"""Metadata-only model logging avoids recording conversation content."""
import logging

def log_query_to_model(callback_context, llm_request):
    logging.getLogger(__name__).info("model_request agent=%s", callback_context.agent_name)

def log_model_response(callback_context, llm_response):
    logging.getLogger(__name__).info("model_response agent=%s", callback_context.agent_name)
