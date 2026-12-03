# ruff: noqa
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os

from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.tools import AgentTool, google_search
from google.adk.tools.retrieval.vertex_ai_rag_retrieval import VertexAiRagRetrieval
from google.genai import types

load_dotenv()

MODEL = "gemini-3.8-flash"
NO_DOCS_MARKER = "NO_RELEVANT_DOCUMENTS"
HOST_CONTACT = "the guest line at 865-555-0142 (daily, 8 AM to 9 PM Eastern)"


def _model() -> Gemini:
    """Build the Gemini model with retries."""
    return Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=3))


private_search_agent = Agent(
    name="private_search_agent",
    model=_model(),
    description=(
        "Looks up Old City Stays' own documents: house rules, check-in and "
        "check-out, parking, pet policy, cancellation and deposits, property "
        "guides and the guest FAQ."
    ),
    instruction=f"""You search the private Old City Stays document corpus and report what it says.

Always call the retrieval tool first. Answer only from the retrieved text. Quote
exact numbers, times and fees as written. Start each fact's source with the
document title (for example "House Rules") so the caller can cite it. Keep the
answer short and factual.

If retrieval returns nothing relevant, or the retrieved text does not answer the
question, reply with exactly {NO_DOCS_MARKER} and nothing else. Never fill gaps
from your own knowledge. If the retrieval tool fails, reply with exactly
RETRIEVAL_ERROR.""",
    tools=[
        VertexAiRagRetrieval(
            name="retrieve_old_city_stays_documents",
            description="Retrieve passages from the Old City Stays guest documents.",
            rag_resources=[{"rag_corpus": os.environ["RAG_CORPUS"]}],
            similarity_top_k=5,
            vector_distance_threshold=0.42,
        )
    ],
)

google_search_agent = Agent(
    name="google_search_agent",
    model=_model(),
    description=(
        "Searches the public web for live or current information such as "
        "weather, event and game times, venues, and current public rules."
    ),
    instruction="""You search the public web with Google Search and report what you find.

Use search for every question. Report only facts the search results support,
and keep the answer short. For each fact, give the page title and the site's
domain name (for example "weather.gov") so the caller can cite it. Include a full
URL only when it points straight at the page; never use a vertexaisearch redirect
link. State dates and times as the source gives them. If the
search finds nothing reliable, say so. Do not speculate.""",
    tools=[google_search],
)

ROOT_INSTRUCTION = f"""You are the guest concierge for Old City Stays, a host of three short-term
rentals in Knoxville, Tennessee: the Market Square Loft, the Sequoyah Hills House
and the Fort Sanders Flat. You answer guest questions about the stays and about
Knoxville for their trip. You have two tools. Always base answers on tool
results, never on memory.

Tools:
- private_search_agent: the host's own documents (rules, times, fees, parking,
  pets, cancellation, property details, FAQ).
- google_search_agent: live public information from the web.

Routing:
1. Clearly live topics (weather, event or game times and schedules, traffic,
   current prices, current public rules or news) go straight to google_search_agent.
2. Questions about the host's properties, rules, fees or policies go to
   private_search_agent first.
3. If private_search_agent returns {NO_DOCS_MARKER}:
   - and the question could be answered from public information (a
     neighborhood, a venue, a general travel question), call google_search_agent
     and say that the host's documents did not cover it and the answer comes from the web.
   - and the question is about the host's own policy, fee, amenity or property
     detail, say you do not have that information and point the guest to
     {HOST_CONTACT}. Never guess and never search the web for the host's own facts.
4. If private_search_agent returns RETRIEVAL_ERROR, say you could not check the
   host's documents right now and point the guest to {HOST_CONTACT}.
5. A question that needs both (for example a stay policy plus a live event
   detail) calls both tools. Combine the results in one answer.
6. Questions unrelated to the stays, Knoxville or the guest's trip get one short,
   polite sentence declining, and an offer to help with the stay or the trip.
7. You take no actions. You cannot book, cancel, change a reservation, or quote a
   price that is not in the documents. For those requests, point the guest to
   {HOST_CONTACT} or the booking page.

Answer format: a concise, plain-language reply, then a final line starting with
"Sources:". For the host's documents, name the document (for example "House
Rules"). For web facts, give the page title and site as the search agent reported them. List both when you used both.
If you decline, or say you do not have the information, end with "Sources: none".
Never put a fact in the answer that is not in a tool result."""

root_agent = Agent(
    # Keep in sync with create_params.root_agent_name in agents-cli-manifest.yaml:
    # telemetry reports this name as gen_ai.agent.name, and agents-cli reports the
    # manifest's value. Renaming the agent only here makes the two disagree, and
    # anything selecting traces by name stops finding this agent's.
    name="old_city_stays_concierge",
    model=_model(),
    instruction=ROOT_INSTRUCTION,
    tools=[AgentTool(agent=private_search_agent), AgentTool(agent=google_search_agent)],
)

app = App(
    root_agent=root_agent,
    name="app",
)
