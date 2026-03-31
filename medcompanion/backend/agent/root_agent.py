"""
agent/root_agent.py — OpenAI-compatible agent loop for MedCompanion.
"""
import logging
import json
import uuid
import asyncio
import inspect
import os
from typing import List, Dict, Any
import openai
from dotenv import load_dotenv

from config import get_settings
from agent.prompts import SYSTEM_PROMPT, TOOL_INSTRUCTIONS
from agent import tools as agent_tools
from services.api_tracker import log_api_call

logger = logging.getLogger(__name__)

load_dotenv()
client = openai.AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
AGENT_MODEL = "gpt-4o-mini"

# ── Tool Schemas (OpenAI Format) ─────────────────────────────────────────────
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_pending_reminder",
            "description": "Find the most recent pending reminder for a patient.",
            "parameters": {
                "type": "object",
                "properties": {
                    "patient_id": {"type": "string"}
                },
                "required": ["patient_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_medicine_video",
            "description": "Analyze a video of a patient taking medicine.",
            "parameters": {
                "type": "object",
                "properties": {
                    "video_path": {"type": "string"}
                },
                "required": ["video_path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_exercise_video",
            "description": "Analyze a video of a patient performing an exercise.",
            "parameters": {
                "type": "object",
                "properties": {
                    "video_path": {"type": "string"},
                    "exercise_name": {"type": "string"},
                    "target_reps": {"type": "integer"}
                },
                "required": ["video_path", "exercise_name", "target_reps"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "save_compliance_record",
            "description": "Save a compliance record to the database after analysis.",
            "parameters": {
                "type": "object",
                "properties": {
                    "reminder_id": {"type": "string"},
                    "status": {"type": "string", "enum": ["completed", "completed_late", "partial", "unclear", "missed"]},
                    "analysis": {"type": "object"},
                    "patient_id": {"type": "string"},
                    "doctor_id": {"type": "string"},
                    "task_name": {"type": "string"},
                    "notes_for_doctor": {"type": "string", "description": "Detailed analysis notes for the doctor dashboard"},
                    "action_observed": {"type": "string", "description": "What action was observed in the video"},
                    "confidence": {"type": "string", "description": "Analysis confidence level: high, medium, or low"},
                    "medicine_form": {"type": "string", "description": "Type of medicine observed: pill, liquid, inhaler, topical, unknown"},
                    "reps_completed": {"type": "integer", "description": "Number of exercise reps completed"},
                    "target_reps": {"type": "integer", "description": "Target number of reps that were scheduled"},
                    "exercise_type": {"type": "string", "description": "Type of exercise detected"},
                    "form_quality": {"type": "string", "description": "Exercise form quality: good, fair, or poor"}
                },
                "required": ["reminder_id", "status", "patient_id", "doctor_id", "task_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "send_telegram_message",
            "description": "Send a Telegram message to the patient.",
            "parameters": {
                "type": "object",
                "properties": {
                    "chat_id": {"type": "string"},
                    "message": {"type": "string"}
                },
                "required": ["chat_id", "message"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_next_task",
            "description": "Get the next scheduled task for a patient.",
            "parameters": {
                "type": "object",
                "properties": {
                    "patient_id": {"type": "string"}
                },
                "required": ["patient_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_patient_schedule",
            "description": "Get the full schedule for a patient.",
            "parameters": {
                "type": "object",
                "properties": {
                    "patient_id": {"type": "string"}
                },
                "required": ["patient_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "log_side_effect",
            "description": "Log a side effect report from a patient.",
            "parameters": {
                "type": "object",
                "properties": {
                    "patient_id": {"type": "string"},
                    "description": {"type": "string"},
                    "doctor_id": {"type": "string"}
                },
                "required": ["patient_id", "description", "doctor_id"]
            }
        }
    }
]

# Mapping schema names to actual functions in agent/tools.py
AVAILABLE_TOOLS = {
    "get_pending_reminder": agent_tools.get_pending_reminder,
    "analyze_medicine_video": agent_tools.analyze_medicine_video,
    "analyze_exercise_video": agent_tools.analyze_exercise_video,
    "save_compliance_record": agent_tools.save_compliance_record,
    "send_telegram_message": agent_tools.send_telegram_message,
    "get_next_task": agent_tools.get_next_task,
    "get_patient_schedule": agent_tools.get_patient_schedule,
    "log_side_effect": agent_tools.log_side_effect,
}

async def run_agent(user_message: str, session_id: str = None) -> str:
    """
    Run the tool-calling agent loop with OpenAI GPT-4o-mini.
    """
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT + "\n\n" + TOOL_INSTRUCTIONS},
        {"role": "user", "content": user_message}
    ]

    final_text = ""
    tool_was_called = False

    max_iterations = 10
    iteration = 0

    while True:
        iteration += 1
        if iteration > max_iterations:
            logger.error("Agent exceeded max iterations, stopping")
            break
        
        i = iteration - 1
        try:
            response = await client.chat.completions.create(
                model=AGENT_MODEL,
                messages=messages,
                tools=TOOL_SCHEMAS,
                tool_choice="auto",
                temperature=0.1,
            )
            if response.usage:
                log_api_call(
                    model=AGENT_MODEL,
                    input_tokens=response.usage.prompt_tokens,
                    output_tokens=response.usage.completion_tokens,
                )
        except Exception as api_error:
            logger.warning(f"API call failed for {AGENT_MODEL} on iteration {i}: {api_error}")
            return "ERROR_ALL_PROVIDERS_FAILED"

        # Validate response structure
        if not response or not response.choices:
            logger.warning(f"Empty response from {AGENT_MODEL} on iteration {i}")
            break

        choice = response.choices[0]
        if not choice or not choice.message:
            logger.warning(f"Empty message from {AGENT_MODEL} on iteration {i}")
            break

        msg = choice.message

        # Build a clean dict to append (some providers return incompatible objects)
        msg_dict = {"role": "assistant"}
        if msg.content:
            msg_dict["content"] = msg.content
            final_text += msg.content

        if msg.tool_calls:
            msg_dict["tool_calls"] = [
                {
                    "id": tc.id or f"call_{i}_{j}",
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    }
                }
                for j, tc in enumerate(msg.tool_calls)
            ]
        messages.append(msg_dict)

        # If no tool calls, the agent is done
        if not msg.tool_calls:
            break

        # Execute each tool call
        for tool_call in msg.tool_calls:
            func_name = tool_call.function.name
            call_id = tool_call.id or f"call_{i}"

            # Parse arguments safely
            try:
                func_args = json.loads(tool_call.function.arguments)
            except (json.JSONDecodeError, TypeError) as e:
                logger.warning(f"Bad tool args from {AGENT_MODEL} for {func_name}: {e}")
                messages.append({
                    "role": "tool",
                    "tool_call_id": call_id,
                    "name": func_name,
                    "content": json.dumps({"error": f"Invalid arguments: {e}"})
                })
                continue

            logger.info(f"Tool call: {func_name}")

            if func_name not in AVAILABLE_TOOLS:
                logger.warning(f"Unknown tool called by {AGENT_MODEL}: {func_name}")
                messages.append({
                    "role": "tool",
                    "tool_call_id": call_id,
                    "name": func_name,
                    "content": json.dumps({"error": f"Unknown tool: {func_name}"})
                })
                continue

            # Execute the tool
            try:
                func = AVAILABLE_TOOLS[func_name]
                result = func(**func_args)
                if inspect.isawaitable(result):
                    result = await result
                tool_was_called = True
            except TypeError as e:
                logger.warning(f"Tool {func_name} argument error: {e}, args={func_args}")
                result = {"error": str(e)}
            except Exception as e:
                logger.error(f"Tool {func_name} execution error: {e}")
                result = {"error": str(e)}

            messages.append({
                "role": "tool",
                "tool_call_id": call_id,
                "name": func_name,
                "content": json.dumps(result) if isinstance(result, (dict, list)) else json.dumps({"result": str(result)})
            })

    # If no tools were called and no text was generated, return None
    # so the caller knows this provider produced nothing useful
    if not final_text.strip() and not tool_was_called:
        logger.warning(f"Provider {AGENT_MODEL} produced no output")
        return "ERROR_ALL_PROVIDERS_FAILED"

    return final_text.strip()
