"""Autonomous Research Agent Service (Phase 10)."""

import logging
import json
import re
from typing import List, Dict, Any, Tuple
from jarvis.core.config import get_settings
from jarvis.services.llm import LLMService
from jarvis.services.automation import AutomationService

logger = logging.getLogger("jarvis.services.research_agent")

RESEARCH_AGENT_SYSTEM_PROMPT = """You are the JARVIS Autonomous Web Research Agent.
Your objective is to answer a user's research query by performing an iterative search-and-navigate loop.
You have access to two tools:
1. `search(query)`: Search the web. Returns titles, URLs, and snippets of top pages.
2. `navigate(url)`: Scrape and fetch the full body text of a specific URL.

You operate in a loop of Thought -> Action -> Observation.
* **Thought**: Reason about what information is missing and plan the next move.
* **Action**: Run one of the tools. Action MUST be formatted exactly as JSON:
  `{"action": "search", "query": "your query string"}` OR
  `{"action": "navigate", "url": "https://example.com"}`
* **Observation**: The results returned by the tool.

When you have collected enough information to thoroughly answer the user's query, output a final report:
* **Thought**: I have all the necessary information.
* **Action**: `{"action": "finalize", "report": "markdown report content"}`

Guidelines for Final Report:
- Present a detailed, structured analysis in Markdown.
- List comparison tables, key details, specs, and dates if relevant.
- Include a list of cited URLs and sources at the end.
- Do NOT output any other text or conversational filler beside the JSON action format.
"""

class ResearchAgentService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.llm = LLMService()
        self.automation = AutomationService()

    async def run_research_loop(self, query: str) -> dict:
        """Execute the autonomous web research loop iteratively."""
        logger.info("Starting autonomous research loop for: %s", query)
        
        history = [
            {"role": "system", "content": RESEARCH_AGENT_SYSTEM_PROMPT},
            {"role": "user", "content": f"Please research and answer: {query}"}
        ]

        visited_urls = set()
        actions_taken = []
        max_iterations = self.settings.research_agent_max_iterations
        max_chars = self.settings.research_agent_scrape_max_chars

        for i in range(max_iterations):
            logger.info("Research Agent loop iteration %d/%d", i + 1, max_iterations)
            try:
                response = await self.llm.chat(history, timeout=120.0)
                response = response.strip()
                
                # Extract JSON block
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
                if not json_match:
                    logger.warning("Research Agent output not formatted as JSON. Retrying with instruction...")
                    history.append({"role": "assistant", "content": response})
                    history.append({
                        "role": "user", 
                        "content": "Invalid response format. You must respond with a JSON action block: "
                                   '{"action": "search", "query": "..."} OR '
                                   '{"action": "navigate", "url": "..."} OR '
                                   '{"action": "finalize", "report": "..."}'
                    })
                    continue

                action_data = json.loads(json_match.group(0))
                action = action_data.get("action")

                if action == "finalize":
                    report = action_data.get("report", "")
                    logger.info("Research Agent completed successfully via finalize.")
                    return {
                        "ok": True,
                        "query": query,
                        "summary": report,
                        "actions_taken": actions_taken
                    }

                elif action == "search":
                    search_query = action_data.get("query", "")
                    logger.info("Research Agent Action: search -> %s", search_query)
                    actions_taken.append(f"search: {search_query}")
                    
                    results = await self.automation.web_search(search_query, max_results=3)
                    observation = "Search results:\n"
                    for idx, r in enumerate(results, 1):
                        observation += f"[{idx}] Title: {r.get('title')}\nURL: {r.get('url')}\nSnippet: {r.get('snippet')}\n\n"
                    
                    history.append({"role": "assistant", "content": response})
                    history.append({"role": "user", "content": f"Observation:\n{observation}"})

                elif action == "navigate":
                    url = action_data.get("url", "")
                    logger.info("Research Agent Action: navigate -> %s", url)
                    actions_taken.append(f"navigate: {url}")
                    
                    if url in visited_urls:
                        observation = "You have already visited this URL. Try checking another source."
                    else:
                        visited_urls.add(url)
                        try:
                            page_text = await self.automation.browser_navigate(url, max_chars=max_chars)
                            observation = f"Page Content from {url}:\n{page_text}"
                        except Exception as e:
                            logger.error("Failed to navigate to %s: %s", url, e)
                            observation = f"Failed to navigate to {url}: {e}"
                    
                    history.append({"role": "assistant", "content": response})
                    history.append({"role": "user", "content": f"Observation:\n{observation}"})
                
                else:
                    logger.warning("Unknown action: %s", action)
                    history.append({"role": "assistant", "content": response})
                    history.append({"role": "user", "content": f"Unknown action: {action}. Please use search, navigate, or finalize."})

            except Exception as e:
                logger.exception("Error in Research Agent iteration: %s", e)
                return {
                    "ok": False,
                    "error": str(e),
                    "query": query,
                    "actions_taken": actions_taken
                }

        # Iteration limit reached fallback
        logger.warning("Research Agent reached maximum iteration limit.")
        # Ask LLM to compile whatever it has into the final report
        history.append({
            "role": "user", 
            "content": "You have reached the maximum step limit. Summarize all findings collected so far into a final report."
        })
        try:
            fallback_response = await self.llm.chat(history, timeout=120.0)
            return {
                "ok": True,
                "query": query,
                "summary": fallback_response.strip(),
                "actions_taken": actions_taken
            }
        except Exception as e:
            return {
                "ok": False,
                "error": f"Iteration limit reached, fallback summary generation failed: {e}",
                "query": query,
                "actions_taken": actions_taken
            }
