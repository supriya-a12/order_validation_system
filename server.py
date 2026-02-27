"""
MCP Server for Order Validation System using FastMCP.

This module exposes validation APIs and workflows via MCP protocol.
PEP 8 compliant implementation.
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

import asyncio
from typing import Any, Dict

from fastmcp import FastMCP
from pydantic import BaseModel, Field

from shared import (
    OrderInput,
    ValidationResult,
    get_settings,
    setup_logger,
)

# Import workflow
sys.path.insert(0, str(Path(__file__).parent.parent / "workflow"))
from workflow.app import validate_order

# Configuration
settings = get_settings()
logger = setup_logger(__name__)

# Initialize FastMCP server
mcp = FastMCP(
    "Order Validation MCP Server",
    dependencies=["fastapi", "httpx", "autogen"],
)


# Tool: Validate Order
@mcp.tool()
async def validate_order_tool(order_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate an order using the complete validation workflow.

    This tool orchestrates all validation agents and returns comprehensive results.

    Args:
        order_data: Order data dictionary conforming to OrderInput schema

    Returns:
        Validation result with status, report, and errors
    """
    try:
        logger.info(f"MCP: Validating order {order_data.get('order_id')}")

        # Parse input
        order_input = OrderInput(**order_data)

        # Execute validation
        result = await validate_order(order_input)

        # Return result as dict
        return result.model_dump()

    except Exception as e:
        logger.error(f"MCP validation error: {str(e)}", exc_info=True)
        return {
            "error": "VALIDATION_ERROR",
            "message": str(e),
            "order_id": order_data.get("order_id", "UNKNOWN"),
        }


# Tool: Check Customer Eligibility
@mcp.tool()
async def check_customer_eligibility(customer_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Check customer eligibility only.

    Args:
        customer_data: Customer data dictionary

    Returns:
        Customer eligibility result
    """
    try:
        import httpx

        url = f"{settings.customer_api_url}/api/v1/validate/customer"
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=customer_data)
            response.raise_for_status()
            return response.json()

    except Exception as e:
        logger.error(f"MCP customer check error: {str(e)}")
        return {"error": str(e)}


# Tool: Check Inventory Availability
@mcp.tool()
async def check_inventory_availability(inventory_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Check inventory and resource availability.

    Args:
        inventory_data: Inventory status data dictionary

    Returns:
        Resource availability result
    """
    try:
        import httpx

        url = f"{settings.inventory_api_url}/api/v1/validate/inventory"
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=inventory_data)
            response.raise_for_status()
            return response.json()

    except Exception as e:
        logger.error(f"MCP inventory check error: {str(e)}")
        return {"error": str(e)}


# Tool: Check Production Capacity
@mcp.tool()
async def check_production_capacity(production_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Check production capacity and schedule feasibility.

    Args:
        production_data: Production requirements dictionary

    Returns:
        Production feasibility result
    """
    try:
        import httpx

        url = f"{settings.production_api_url}/api/v1/validate/production"
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=production_data)
            response.raise_for_status()
            return response.json()

    except Exception as e:
        logger.error(f"MCP production check error: {str(e)}")
        return {"error": str(e)}


# Tool: Check Compliance
@mcp.tool()
async def check_compliance(compliance_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Check compliance with policies and standards.

    Args:
        compliance_data: Compliance check request dictionary

    Returns:
        Compliance status result
    """
    try:
        import httpx

        url = f"{settings.compliance_api_url}/api/v1/validate/compliance"
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=compliance_data)
            response.raise_for_status()
            return response.json()

    except Exception as e:
        logger.error(f"MCP compliance check error: {str(e)}")
        return {"error": str(e)}


# Resource: Validation Schema
@mcp.resource("validation://schema")
def get_validation_schema() -> str:
    """
    Get the validation schema documentation.

    Returns:
        JSON schema for order validation
    """
    return OrderInput.model_json_schema().__str__()


# Resource: API Endpoints
@mcp.resource("validation://endpoints")
def get_api_endpoints() -> Dict[str, str]:
    """
    Get list of available API endpoints.

    Returns:
        Dictionary of API endpoints
    """
    return {
        "customer_api": settings.customer_api_url,
        "inventory_api": settings.inventory_api_url,
        "production_api": settings.production_api_url,
        "compliance_api": settings.compliance_api_url,
        "dashboard": settings.dashboard_url,
    }


# Prompt: Validation Guidelines
@mcp.prompt()
def validation_guidelines() -> str:
    """
    Get validation guidelines prompt.

    Returns:
        Validation guidelines text
    """
    return """
    Order Validation Guidelines:

    1. Customer Eligibility:
       - Verify credit status (must be GOOD or EXCELLENT)
       - Check warranty validity and coverage
       - Assess customer risk score (must be ≤ 0.3)
       - Review payment history

    2. Resource Availability:
       - Verify material inventory levels
       - Check material quality specifications
       - Confirm resource allocation status
       - Validate lead times

    3. Production Capacity:
       - Assess current capacity utilization
       - Check for schedule conflicts
       - Verify equipment availability
       - Predict potential bottlenecks

    4. Compliance:
       - Verify policy compliance (POL-001, POL-002, POL-003)
       - Check standards adherence (ISO-9001, ISO-14001)
       - Validate safety protocols
       - Ensure documentation completeness

    5. Decision Criteria:
       - All validations must PASS for approval
       - AI confidence score must be ≥ 0.85
       - Critical errors require immediate rejection
       - Major errors should be flagged for review
    """


if __name__ == "__main__":
    # Run MCP server
    logger.info("Starting Order Validation MCP Server")
    mcp.run()
