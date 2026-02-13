import json
import uuid
from typing import Any

import anthropic
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import get_settings
from models.salon import Service, SubService, Branch, Stylist
from models.appointment import Appointment, AppointmentStatus
from models.user import User
from services.notification_service import create_booking_notifications
from chatbot.prompts import SYSTEM_PROMPT, TOOL_DEFINITIONS

settings = get_settings()


class ChatbotEngine:
    def __init__(self, db: AsyncSession, user: User):
        self.db = db
        self.user = user
        self.client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        self.client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

    async def _execute_tool(self, tool_name: str, tool_input: dict) -> str:
        """Execute a tool call and return the result as a JSON string."""
        try:
            if tool_name == "get_services":
                return await self._get_services()
            elif tool_name == "get_sub_services":
                return await self._get_sub_services(tool_input["service_id"])
            elif tool_name == "get_branches":
                return await self._get_branches()
            elif tool_name == "get_stylists":
                return await self._get_stylists(tool_input["branch_id"])
            elif tool_name == "create_appointment":
                return await self._create_appointment(tool_input)
            else:
                return json.dumps({"error": f"Unknown tool: {tool_name}"})
        except Exception as e:
            return json.dumps({"error": str(e)})

    async def _get_services(self) -> str:
        result = await self.db.execute(
            select(Service).where(Service.is_active == True).order_by(Service.name)
        )
        services = result.scalars().all()
        return json.dumps(
            [
                {
                    "id": str(s.id),
                    "name": s.name,
                    "description": s.description,
                }
                for s in services
            ]
        )

    async def _get_sub_services(self, service_id: str) -> str:
        result = await self.db.execute(
            select(SubService)
            .where(
                SubService.service_id == uuid.UUID(service_id),
                SubService.is_active == True,
            )
            .order_by(SubService.name)
        )
        sub_services = result.scalars().all()
        return json.dumps(
            [
                {
                    "id": str(ss.id),
                    "name": ss.name,
                    "description": ss.description,
                    "duration_minutes": ss.duration_minutes,
                    "price": float(ss.price),
                }
                for ss in sub_services
            ]
        )

    async def _get_branches(self) -> str:
        result = await self.db.execute(
            select(Branch).where(Branch.is_active == True).order_by(Branch.name)
        )
        branches = result.scalars().all()
        return json.dumps(
            [
                {
                    "id": str(b.id),
                    "name": b.name,
                    "address": b.address,
                    "city": b.city,
                    "phone": b.phone,
                    "opening_time": b.opening_time,
                    "closing_time": b.closing_time,
                }
                for b in branches
            ]
        )

    async def _get_stylists(self, branch_id: str) -> str:
        result = await self.db.execute(
            select(Stylist)
            .where(
                Stylist.branch_id == uuid.UUID(branch_id),
                Stylist.is_active == True,
            )
            .order_by(Stylist.name)
        )
        stylists = result.scalars().all()
        return json.dumps(
            [
                {
                    "id": str(st.id),
                    "name": st.name,
                    "specialization": st.specialization,
                    "experience_years": st.experience_years,
                }
                for st in stylists
            ]
        )

    async def _create_appointment(self, tool_input: dict) -> str:
        """Create an appointment and trigger notifications."""
        # Fetch sub-service for price and duration
        result = await self.db.execute(
            select(SubService).where(
                SubService.id == uuid.UUID(tool_input["sub_service_id"])
            )
        )
        sub_service = result.scalar_one_or_none()
        if not sub_service:
            return json.dumps({"error": "Sub-service not found"})

        appointment = Appointment(
            user_id=self.user.id,
            branch_id=uuid.UUID(tool_input["branch_id"]),
            stylist_id=uuid.UUID(tool_input["stylist_id"]),
            sub_service_id=uuid.UUID(tool_input["sub_service_id"]),
            preferred_date=tool_input["preferred_date"],
            preferred_time=tool_input["preferred_time"],
            price=float(sub_service.price),
            duration_minutes=sub_service.duration_minutes,
            status=AppointmentStatus.PENDING,
            notes=tool_input.get("notes"),
        )
        self.db.add(appointment)
        await self.db.commit()
        await self.db.refresh(appointment)

        # Create notifications for user, owner, and stylist
        notifications = await create_booking_notifications(appointment.id, self.db)

        return json.dumps(
            {
                "success": True,
                "appointment_id": str(appointment.id),
                "status": appointment.status.value,
                "notifications_sent": len(notifications),
                "notification_recipients": [
                    {"type": n.recipient_type.value, "identifier": n.recipient_identifier}
                    for n in notifications
                ],
            }
        )

    async def process_message(
        self, conversation_history: list[dict[str, Any]], user_message: str
    ) -> str:
        """
        Process a user message through the LLM with tool calling.
        Returns the assistant's final text response.
        """
        # Build the system prompt with user context
        user_name = self.user.name or "there"
        system = f"{SYSTEM_PROMPT}\n\n## User Context\n- User name: {user_name}\n- User phone: {self.user.phone}"

        # Add the new user message
        messages = conversation_history + [{"role": "user", "content": user_message}]

        # LLM conversation loop (handles multi-turn tool calling)
        max_iterations = 10  # Safety limit
        iteration = 0

        while iteration < max_iterations:
            iteration += 1

            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1024,
                system=system,
                tools=TOOL_DEFINITIONS,
                messages=messages,
            )

            # Check if there are tool calls to process
            if response.stop_reason == "tool_use":
                # Add assistant response to messages
                messages.append({"role": "assistant", "content": response.content})

                # Process each tool call
                tool_results = []
                for block in response.content:
                    if block.type == "tool_use":
                        result = await self._execute_tool(block.name, block.input)
                        tool_results.append(
                            {
                                "type": "tool_result",
                                "tool_use_id": block.id,
                                "content": result,
                            }
                        )

                # Add tool results to messages
                messages.append({"role": "user", "content": tool_results})

            else:
                # No more tool calls — extract final text response
                text_parts = []
                for block in response.content:
                    if hasattr(block, "text"):
                        text_parts.append(block.text)

                return "\n".join(text_parts)

        return "I'm sorry, I encountered an issue processing your request. Please try again."
