"""Simple Google ADK agent with Python function tools."""

from datetime import datetime, timezone
from google.adk.agents import Agent, SequentialAgent
from .instructions import INSTRUCTIONS
from pydantic import BaseModel, Field
from google.adk.tools import ToolContext

# Sample in-memory order store for the demo tools.
ORDERS = {
    "ORD-1001": {
        "customer": "Priya Nair",
        "email": "priya@example.com",
        "item": "Pro Plan",
        "quantity": 1,
        "billing_status": "charged_twice",
        "payment_method": "Credit Card",
        "total": 49.00,
        "shipping_status": "not_applicable",
        "tracking_id": None,
        "support_ticket": None
    },
    "ORD-1002": {
        "customer": "Sam Okoye",
        "email": "sam@example.com",
        "item": "Pro Scanner",
        "quantity": 1,
        "billing_status": "paid",
        "payment_method": "PayPal",
        "total": 199.00,
        "shipping_status": "in_transit",
        "tracking_id": "TRK-5002",
        "estimated_delivery": "2026-12-23",
        "support_ticket": None
    },
    "ORD-1003": {
        "customer": "Lena Fischer",
        "email": "lena@example.com",
        "item": "Team Seat",
        "quantity": 2,
        "billing_status": "paid",
        "payment_method": "Credit Card",
        "total": 58.00,
        "shipping_status": "delivered",
        "tracking_id": "TRK-5003",
        "delivery_date": "2026-12-18",
        "support_ticket": None
    },
    "ORD-1004": {
        "customer": "Daniel Kim",
        "email": "daniel@example.com",
        "item": "Pro Scanner",
        "quantity": 1,
        "billing_status": "payment_pending",
        "payment_method": "Bank Transfer",
        "total": 199.00,
        "shipping_status": "not_shipped",
        "tracking_id": None,
        "support_ticket": None
    },
    "ORD-1005": {
        "customer": "Aisha Patel",
        "email": "aisha@example.com",
        "item": "Pro Plan",
        "quantity": 1,
        "billing_status": "refund_requested",
        "payment_method": "Credit Card",
        "total": 49.00,
        "shipping_status": "not_applicable",
        "tracking_id": None,
        "support_ticket": "TKT-2005"
    }
}

def lookup_order(order_id: str) -> dict:
    """Look up an order by its ID (for example, 'ORD-1001').

    Args:
        order_id: The order identifier, such as 'ORD-1001'.

    Returns:
        A dict with status ('found' or 'not_found') and order details if found.
    """
    order = ORDERS.get(order_id.strip().upper())
    if not order:
        return {"status": "not_found", "message": f"No order found with ID '{order_id}'."}
    return {"status": "found", "order_id": order_id.strip().upper(), **order}


def create_support_ticket(order_id: str, reason: str, priority: str = "medium") -> dict:
    """Create a support ticket for a customer order.

    Args:
        order_id: The related order ID.
        reason: Short description of the customer's issue.
        priority: One of 'low', 'medium', or 'high'.

    Returns:
        A dict confirming the new ticket ID and timestamp.
    """
    ticket_id = f"TKT-{abs(hash((order_id, reason))) % 9000 + 1000}"
    return {
        "status": "created",
        "ticket_id": ticket_id,
        "order_id": order_id.strip().upper(),
        "priority": priority,
        "reason": reason,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }

class BillingResult(BaseModel):
    order_id: str
    billing_status: str
    total: int

# class ShippingResult(BaseModel):
#     order_id: str
#     shipping_status: str
#     tracking_id: str | None = None

def check_shipping_status(order_id: str) -> dict:
    """
    Checks the shipping and delivery status of a customer order.

    Args:
        order_id: Unique customer order ID.

    Returns:
        Dictionary containing the order ID and shipping status,
        or an error message if the order is not found.
    """
    d = lookup_order(order_id)
    status = d.get('status')
    if status == 'found':
        shipping_status = d.get('shipping_status')
        tracking_id = d.get('tracking_id')
        return {"order_id": order_id.strip().upper(), "shipping_status":shipping_status, "tracking_id":tracking_id}
    else:
        return d.get('message')

def check_billing_status(order_id: str, tool_context: ToolContext) -> dict:
    """
    Checks the billing status of a customer order.

    Args:
        order_id: Unique customer order ID.

    Returns:
        Dictionary containing the order ID and billing status,
        or an error message if the order is not found.
    """
    d = lookup_order(order_id)
    if d.get('status')=='found':
        result = {"order_id": order_id.strip().upper(),
                  "billing_status":d.get('billing_status'), 
                  "total": d.get('total')}
    else:
        result = {"status": 'not found', 
                  'message': d.get('message')}

    tool_context.state['billing_result'] = result

    return result


###
## AGENTS
###
billing_agent = Agent(
    name="billing_agent",
    model="gemini-3.1-flash-lite",
    description="Specialist agent responsible for handling customer billing and payment issues.",
    instruction="""
    You are a billing specialist.

    Your responsibilities:
    1. Check customer billing status using check_billing_status.
    2. Identify duplicate charges.
    3. Identify pending payments.
    4. Identify refund-related issues.
    5. Report the billing status clearly.

    Always use the check_billing_status tool when checking an order.
    Do not invent billing information.
    """,
    tools=[check_billing_status], #tool itself writes the structured result into the session state
)

shipping_agent = Agent(
    name="shipping_agent",
    model="gemini-3.1-flash-lite",
    description="Specialist agent responsible for handling customer shipping, delivery, and tracking inquiries.",
    instruction="""
    You are a shipping specialist.

    Your responsibilities:
    1. Check customer shipping status using check_shipping_status.
    2. Identify orders that are in transit.
    3. Identify orders that have been delivered.
    4. Identify orders that have not been shipped.
    5. Report shipping information clearly.

    Before checking shipping status:
    - Review the previous billing agent's using {billing_result} result.
    - Consider any billing issue when explaining the shipping status.
    - Do not change or assume the billing status.

    Always use the check_shipping_status tool when checking an order.
    
    Do not invent shipping information.
    """,
    tools=[check_shipping_status],
)

support_workflow = SequentialAgent(
    name="support_workflow",
    description="Processes billing first, then checks shipping.",
    sub_agents=[
        billing_agent,
        shipping_agent,
    ],
)

root_agent = Agent(
    name="support_agent",
    model="gemini-3.1-flash-lite",
    description="Customer support assistant that looks up orders and opens support tickets.",
    instruction=INSTRUCTIONS,
    tools = [lookup_order, create_support_ticket],
    sub_agents=[support_workflow],
)

