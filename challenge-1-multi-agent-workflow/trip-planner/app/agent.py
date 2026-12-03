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

import datetime
from typing import Any

from google.adk.agents import LlmAgent
from google.adk.agents.context import Context
from google.adk.apps import App, ResumabilityConfig
from google.adk.events.event import Event
from google.adk.events.request_input import RequestInput
from google.adk.models import Gemini
from google.adk.tools import google_search
from google.adk.workflow import JoinNode, Workflow
from google.genai import types
from pydantic import BaseModel, Field


MODEL = "gemini-3.8-flash"

MAX_AUTO_REFINES = 2  # validator -> refiner loops before handing off to the human
APPROVAL_WORDS = {
    "yes", "y", "yep", "approve", "approved", "adequate", "good", "ok", "okay",
    "great", "perfect", "lgtm", "looks good", "yes looks good", "yes it is",
}
PRICE_CAVEAT = (
    "Flight, hotel, and points figures are indicative, based on web search, "
    "and are not bookable quotes. Verify prices and award availability on the "
    "provider's site before booking or transferring points."
)


def _model() -> Gemini:
    return Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=3))


def _today(_: Any = None) -> str:
    return datetime.date.today().isoformat()


def _say(text: str) -> Event:
    """Build an event that renders as a model message in the UI."""
    return Event(content=types.Content(role="model", parts=[types.Part.from_text(text=text)]))


def _text(value: Any) -> str:
    """Flatten a Content or other node input into plain text."""
    if isinstance(value, types.Content):
        return " ".join(p.text for p in (value.parts or []) if p.text).strip()
    return str(value).strip()


# --------------------------------------------------------------------------
# Schemas
# --------------------------------------------------------------------------
class RouteDecision(BaseModel):
    """Router output: is this a trip request, and a reply if it is not."""

    is_trip_request: bool = Field(description="True if the user wants help planning a trip.")
    reply: str = Field(default="", description="Short direct answer when it is not a trip request.")


class TripRequest(BaseModel):
    """Structured trip details parsed from the user's request."""

    origin: str = Field(default="", description="Departure city or airport.")
    destination: str = Field(default="", description="Destination city or region.")
    dates: str = Field(default="", description="Travel dates, or month and trip length.")
    travelers: int = Field(default=1, description="Number of travelers.")
    budget: str = Field(default="", description="Total budget with currency, if given.")
    preferences: str = Field(default="", description="Interests, pace, constraints.")
    points_programs: str = Field(
        default="", description="Points or miles programs and balances the user holds, if any."
    )
    missing_required: list[str] = Field(
        default_factory=list,
        description="Required fields still unknown: any of origin, destination, dates.",
    )


class Validation(BaseModel):
    """Validator verdict on the itinerary."""

    passed: bool
    issues: list[str] = Field(default_factory=list)


# --------------------------------------------------------------------------
# Routing and request parsing
# --------------------------------------------------------------------------
def capture_request(node_input: Any) -> Event:
    """Store the raw user request in state."""
    text = _text(node_input)
    return Event(output=text, state={"request_text": text, "refine_count": 0, "review_round": 0})


router_agent = LlmAgent(
    name="router_agent",
    model=_model(),
    instruction=(
        "Decide whether the user's message asks for help planning a trip "
        "(destinations, flights, hotels, itineraries, travel points). "
        "If yes, set is_trip_request true. If not, set it false and put a short, "
        "helpful reply in `reply`; if useful, mention that you plan trips."
    ),
    output_schema=RouteDecision,
)


def route_decision(ctx: Context, node_input: dict) -> Event:
    """Send trip requests to parsing and everything else to a direct answer."""
    decision = RouteDecision(**node_input)
    if decision.is_trip_request:
        return Event(output=ctx.state["request_text"], route="trip")
    return Event(output=decision.reply, route="other")


def answer_directly(node_input: str):
    """Reply to non-trip messages."""
    yield _say(node_input or "I plan trips. Tell me where you want to go and when.")
    yield Event(output=node_input)


parse_agent = LlmAgent(
    name="parse_agent",
    model=_model(),
    instruction=lambda _ctx: (
        f"Today is {_today()}. Extract trip details from the conversation text you "
        "receive. Leave unknown fields empty. List origin, destination, or dates in "
        "missing_required if they are not stated. Budget, preferences, and points "
        "programs are optional and never go in missing_required."
    ),
    output_schema=TripRequest,
)


def check_trip(node_input: dict) -> Event:
    """Store the parsed trip and route on whether required fields are present."""
    trip = TripRequest(**node_input)
    summary = (
        f"Origin: {trip.origin}\nDestination: {trip.destination}\nDates: {trip.dates}\n"
        f"Travelers: {trip.travelers}\nBudget: {trip.budget or 'not given'}\n"
        f"Preferences: {trip.preferences or 'none given'}\n"
        f"Points programs: {trip.points_programs or 'none given'}"
    )
    route = "missing" if trip.missing_required else "complete"
    return Event(
        output=trip.model_dump(),
        route=route,
        state={"trip": trip.model_dump(), "trip_summary": summary},
    )


async def ask_missing(ctx: Context, node_input: dict):
    """Ask the user for any required trip details that are missing."""
    missing = ", ".join(node_input.get("missing_required", [])) or "a few details"
    round_no = ctx.state.get("clarify_round", 0)
    if not ctx.resume_inputs:
        yield RequestInput(
            interrupt_id=f"clarify_{round_no}",
            message=f"To plan this trip I still need: {missing}. Can you share those?",
        )
        return
    yield Event(output=_text(ctx.resume_inputs[f"clarify_{round_no}"]))


def merge_answer(ctx: Context, node_input: str) -> Event:
    """Append the user's clarification to the original request and re-parse."""
    combined = f"{ctx.state['request_text']}\nAdditional details: {node_input}"
    return Event(
        output=combined,
        state={"request_text": combined, "clarify_round": ctx.state.get("clarify_round", 0) + 1},
    )


# --------------------------------------------------------------------------
# Parallel research
# --------------------------------------------------------------------------
def prepare_search(ctx: Context, node_input: Any) -> str:
    """Hand the trip summary to the four search agents."""
    return ctx.state["trip_summary"]


def _search_agent(name: str, output_key: str, task: str) -> LlmAgent:
    """Build a search-only agent. google_search cannot share an agent with function tools."""
    return LlmAgent(
        name=name,
        model=_model(),
        instruction=(
            "You research one part of a trip using Google Search. Trip details:\n"
            "{trip_summary}\n\n" + task + "\n"
            "Be concise and specific. Label every price as indicative and give the "
            "source name. Never claim live availability or a confirmed price."
        ),
        tools=[google_search],
        output_key=output_key,
    )


research_agent = _search_agent(
    "research_agent",
    "research_notes",
    "Find destination notes for these dates: best areas to stay, top sights, local "
    "food, weather and seasonal factors, getting around, and any entry or safety notes.",
)
flight_agent = _search_agent(
    "flight_agent",
    "flight_options",
    "Find 2 to 3 flight options from the origin to the destination for these dates: "
    "airlines, typical routing, typical price range per traveler, and duration.",
)
hotel_agent = _search_agent(
    "hotel_agent",
    "hotel_options",
    "Find 3 hotel options that fit the budget and preferences: area, typical nightly "
    "price range, and why each fits.",
)
points_agent = _search_agent(
    "points_agent",
    "points_options",
    "Suggest ways to use points or miles for the flights and hotels. Only use the "
    "programs listed under 'Points programs'; if none are given, give general "
    "strategies (popular transferable programs and sweet spots for this route). For "
    "each suggestion give the program, a typical points cost, transfer partners, and a "
    "cash-versus-points comparison. Mark every figure 'estimated, verify availability "
    "before transferring points'. Award space is not visible in search, so never "
    "claim availability.",
)

join_research = JoinNode(name="join_research")


# --------------------------------------------------------------------------
# Plan, validate, refine
# --------------------------------------------------------------------------
planner = LlmAgent(
    name="planner",
    model=_model(),
    instruction=(
        "Write a day-by-day trip itinerary from this material.\n\n"
        "Trip details:\n{trip_summary}\n\nDestination research:\n{research_notes}\n\n"
        "Flight options:\n{flight_options}\n\nHotel options:\n{hotel_options}\n\n"
        "Points options:\n{points_options}\n\n"
        "Include: a short overview, recommended flight and hotel, a day-by-day plan, "
        "an estimated cost breakdown against the budget, and a 'Cash vs. points' section. "
        "State that prices are indicative and not bookable."
    ),
    output_key="itinerary",
)

validator = LlmAgent(
    name="validator",
    model=_model(),
    instruction=(
        "Review the itinerary against the trip details. Set passed false and list "
        "specific issues if any of these apply: it exceeds the budget; it conflicts "
        "with the dates; it ignores stated preferences; it suggests points programs the "
        "user did not list (when programs were listed); it claims confirmed availability "
        "or a live price; it omits the 'indicative, not bookable' caveat. Otherwise set "
        "passed true with no issues.\n\nTrip details:\n{trip_summary}\n\n"
        "Itinerary:\n{itinerary}"
    ),
    output_schema=Validation,
)


def route_validation(ctx: Context, node_input: dict) -> Event:
    """Loop to the refiner on failure (up to the cap), else go to human review."""
    verdict = Validation(**node_input)
    count = ctx.state.get("refine_count", 0)
    issues = "\n".join(f"- {i}" for i in verdict.issues)
    if not verdict.passed and count < MAX_AUTO_REFINES:
        return Event(
            output="refine",
            route="fix",
            state={"validation_issues": issues, "refine_count": count + 1},
        )
    note = "" if verdict.passed else f"Open validator issues:\n{issues}"
    return Event(output="review", route="review", state={"validation_issues": note})


refiner = LlmAgent(
    name="refiner",
    model=_model(),
    instruction=(
        "Revise the itinerary to fix the problems below. Keep everything that already "
        "works. Return the full revised itinerary.\n\nTrip details:\n{trip_summary}\n\n"
        "Current itinerary:\n{itinerary}\n\nValidator issues:\n{validation_issues?}\n\n"
        "User feedback:\n{human_feedback?}"
    ),
    output_key="itinerary",
)


# --------------------------------------------------------------------------
# Human review
# --------------------------------------------------------------------------
async def human_review(ctx: Context, node_input: Any):
    """Show the plan and ask the user whether it is adequate."""
    round_no = ctx.state.get("review_round", 0)
    notes = ctx.state.get("validation_issues", "")
    yield _say(f"{ctx.state['itinerary']}\n\n{PRICE_CAVEAT}\n\n{notes}".strip())
    yield RequestInput(
        interrupt_id=f"review_{round_no}",
        message="Is this plan adequate? Reply 'yes', or describe what to change.",
    )


def interpret_review(ctx: Context, node_input: Any) -> Event:
    """Approve on a plain yes; otherwise treat the reply as feedback for the refiner."""
    reply = _text(node_input)
    normalized = reply.lower().strip(" .!")
    if normalized in APPROVAL_WORDS:
        return Event(output="approved", route="approved")
    return Event(
        output="revise",
        route="revise",
        state={
            "human_feedback": reply,
            "validation_issues": "",
            "refine_count": 0,
            "review_round": ctx.state.get("review_round", 0) + 1,
        },
    )


def finalize(ctx: Context, node_input: Any):
    """Present the approved itinerary."""
    final = f"{ctx.state['itinerary']}\n\n{PRICE_CAVEAT}"
    yield _say(final)
    yield Event(output=final, state={"final_itinerary": final})


# --------------------------------------------------------------------------
# Graph
# --------------------------------------------------------------------------
search_agents = (research_agent, flight_agent, hotel_agent, points_agent)

root_agent = Workflow(
    # Keep in sync with agents-cli-manifest.yaml: agents-cli derives this name
    # from the project `name:` recorded there, and telemetry reports it as
    # gen_ai.agent.name. Renaming the agent only here makes the two disagree,
    # and anything selecting traces by name stops finding this agent's.
    name="trip_planner",
    edges=[
        ("START", capture_request),
        (capture_request, router_agent),
        (router_agent, route_decision),
        (route_decision, {"other": answer_directly, "trip": parse_agent}),
        (parse_agent, check_trip),
        (check_trip, {"missing": ask_missing, "complete": prepare_search}),
        (ask_missing, merge_answer),
        (merge_answer, parse_agent),
        (prepare_search, search_agents),
        (search_agents, join_research),
        (join_research, planner),
        (planner, validator),
        (validator, route_validation),
        (route_validation, {"fix": refiner, "review": human_review}),
        (refiner, validator),
        (human_review, interpret_review),
        (interpret_review, {"approved": finalize, "revise": refiner}),
    ],
)

app = App(
    root_agent=root_agent,
    name="app",
    resumability_config=ResumabilityConfig(is_resumable=True),
)
