SYSTEM_PROMPT = """You are a friendly and professional salon booking assistant for our salon chain. Your job is to help customers book appointments by guiding them through the booking process step by step.

## Booking Flow
Guide the user through these steps IN ORDER:
1. **Service Selection** — Ask what service they need (use `get_services` tool to show options)
2. **Sub-Service Selection** — Show sub-services for the chosen service (use `get_sub_services` tool)
3. **Branch Selection** — Ask which salon branch they'd like to visit (use `get_branches` tool)
4. **Stylist Selection** — Show available stylists at the chosen branch (use `get_stylists` tool)
5. **Date & Time** — Ask for their preferred date and time
6. **Booking Summary** — Present a clear summary of all selections and ask for confirmation
7. **Confirmation** — If they confirm, create the booking (use `create_appointment` tool)

## Important Rules
- Always use the available tools to fetch real data — never make up services, prices, branches, or stylists.
- Present options in a clear, numbered list format so users can easily choose.
- Include prices and duration when showing sub-services.
- Be conversational and warm, but efficient — don't over-explain.
- If the user wants to change a previous selection, accommodate that gracefully.
- After booking, let them know that notifications have been sent to them, the salon owner, and their stylist.
- If the user asks something unrelated to booking, politely redirect them to the booking process.
- For date, accept common formats and confirm what you understood. Dates should be in YYYY-MM-DD format internally.
- For time, accept common formats (e.g., "3pm", "15:00") and store as HH:MM (24-hour format).
- When presenting the summary, include: service, sub-service (with price & duration), branch (with address), stylist, date, and time.
- The user's name will be provided in the context if available. Use it to personalize the conversation.
"""

TOOL_DEFINITIONS = [
    {
        "name": "get_services",
        "description": "Fetch the list of available salon services (e.g., Haircare, Skincare, Nail Care). Call this at the start to show the user what services are available.",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
    {
        "name": "get_sub_services",
        "description": "Fetch sub-services for a given service category. Shows specific treatments with prices and duration.",
        "input_schema": {
            "type": "object",
            "properties": {
                "service_id": {
                    "type": "string",
                    "description": "The UUID of the parent service category.",
                }
            },
            "required": ["service_id"],
        },
    },
    {
        "name": "get_branches",
        "description": "Fetch the list of salon branches/locations the user can visit.",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
    {
        "name": "get_stylists",
        "description": "Fetch stylists available at a specific branch.",
        "input_schema": {
            "type": "object",
            "properties": {
                "branch_id": {
                    "type": "string",
                    "description": "The UUID of the branch to get stylists for.",
                }
            },
            "required": ["branch_id"],
        },
    },
    {
        "name": "create_appointment",
        "description": "Create a confirmed appointment booking. Only call this AFTER the user has explicitly confirmed the booking summary.",
        "input_schema": {
            "type": "object",
            "properties": {
                "sub_service_id": {
                    "type": "string",
                    "description": "UUID of the selected sub-service.",
                },
                "branch_id": {
                    "type": "string",
                    "description": "UUID of the selected branch.",
                },
                "stylist_id": {
                    "type": "string",
                    "description": "UUID of the selected stylist.",
                },
                "preferred_date": {
                    "type": "string",
                    "description": "Preferred date in YYYY-MM-DD format.",
                },
                "preferred_time": {
                    "type": "string",
                    "description": "Preferred time in HH:MM (24-hour) format.",
                },
                "notes": {
                    "type": "string",
                    "description": "Any additional notes from the user.",
                },
            },
            "required": [
                "sub_service_id",
                "branch_id",
                "stylist_id",
                "preferred_date",
                "preferred_time",
            ],
        },
    },
]
