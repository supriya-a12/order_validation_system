"""
Order Validation Workflow using Microsoft Agent Framework.

This module implements AI agents with A2A protocol compliance for order validation.
PEP 8 compliant implementation.
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

import asyncio
import json
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

import httpx
from autogen import AssistantAgent, UserProxyAgent, GroupChat, GroupChatManager

from shared import (
    CustomerServiceRouting,
    ErrorCategory,
    ErrorSeverity,
    FlaggedError,
    OrderInput,
    PriorityLevel,
    ValidationReport,
    ValidationResult,
    ValidationStatus,
    calculate_ai_confidence,
    determine_priority,
    format_error_code,
    get_settings,
    setup_logger,
)

# Configuration
settings = get_settings()
logger = setup_logger(__name__)


class OrderValidationWorkflow:
    """
    Order validation workflow using Microsoft Agent Framework.

    Implements A2A (Agent-to-Agent) protocol for coordinated validation.
    """

    def __init__(self) -> None:
        """Initialize the workflow with agents."""
        self.settings = get_settings()
        self.logger = setup_logger(__name__)
        self.http_client = httpx.AsyncClient(timeout=30.0)

        # Configure LLM for agents
        self.llm_config = {
            "model": settings.openai_model,
            "api_key": settings.openai_api_key,
            "temperature": settings.openai_temperature,
            "max_tokens": settings.openai_max_tokens,
        }

        # Initialize agents
        self._initialize_agents()

    def _initialize_agents(self) -> None:
        """Initialize validation agents with A2A protocol compliance."""
        # Customer Eligibility Agent
        self.customer_agent = AssistantAgent(
            name="CustomerEligibilityAgent",
            system_message="""You are a customer eligibility validation agent.
            Your role is to validate customer credit status, warranty, and risk assessment.
            Use the Customer API to perform validations.
            Report results in structured format following A2A protocol.
            """,
            llm_config=self.llm_config,
        )

        # Resource Availability Agent
        self.inventory_agent = AssistantAgent(
            name="ResourceAvailabilityAgent",
            system_message="""You are a resource and material availability agent.
            Your role is to validate inventory levels and resource allocation.
            Use the Inventory API to check material and resource availability.
            Report results in structured format following A2A protocol.
            """,
            llm_config=self.llm_config,
        )

        # Production Capacity Agent
        self.production_agent = AssistantAgent(
            name="ProductionCapacityAgent",
            system_message="""You are a production capacity validation agent.
            Your role is to validate production capacity and schedule feasibility.
            Use the Production API to check capacity and identify bottlenecks.
            Report results in structured format following A2A protocol.
            """,
            llm_config=self.llm_config,
        )

        # Compliance Agent
        self.compliance_agent = AssistantAgent(
            name="ComplianceAgent",
            system_message="""You are a compliance verification agent.
            Your role is to validate policy compliance and standards adherence.
            Use the Compliance API to verify policies and standards.
            Report results in structured format following A2A protocol.
            """,
            llm_config=self.llm_config,
        )

        # Coordinator Agent
        self.coordinator_agent = AssistantAgent(
            name="ValidationCoordinator",
            system_message="""You are the validation coordinator agent.
            Your role is to coordinate all validation agents and compile final results.
            Ensure all validations are completed and generate comprehensive reports.
            Follow A2A protocol for agent communication.
            Make final approval/rejection decisions based on all validation results.
            """,
            llm_config=self.llm_config,
        )

        # User proxy for initiating validation
        self.user_proxy = UserProxyAgent(
            name="OrderValidationInitiator",
            human_input_mode="NEVER",
            code_execution_config=False,
        )

    async def validate_customer_eligibility(
        self, order_input: OrderInput
    ) -> Dict[str, Any]:
        """
        Validate customer eligibility via Customer API.

        Args:
            order_input: Order input data

        Returns:
            Customer eligibility validation result
        """
        try:
            url = f"{settings.customer_api_url}/api/v1/validate/customer"
            response = await self.http_client.post(
                url, json=order_input.customer_data.model_dump()
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            self.logger.error(f"Customer validation API error: {str(e)}")
            return {
                "status": "FAIL",
                "credit_status": "UNKNOWN",
                "warranty_valid": False,
                "ai_confidence_score": 0.0,
                "issues": [f"API Error: {str(e)}"],
            }

    async def validate_inventory(self, order_input: OrderInput) -> Dict[str, Any]:
        """
        Validate inventory and resources via Inventory API.

        Args:
            order_input: Order input data

        Returns:
            Inventory validation result
        """
        try:
            url = f"{settings.inventory_api_url}/api/v1/validate/inventory"
            response = await self.http_client.post(
                url, json=order_input.inventory_status.model_dump()
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            self.logger.error(f"Inventory validation API error: {str(e)}")
            return {
                "status": "FAIL",
                "material_status": "UNAVAILABLE",
                "resource_status": "UNAVAILABLE",
                "missing_materials": [f"API Error: {str(e)}"],
                "unavailable_resources": [],
            }

    async def validate_production(self, order_input: OrderInput) -> Dict[str, Any]:
        """
        Validate production capacity via Production API.

        Args:
            order_input: Order input data

        Returns:
            Production validation result
        """
        try:
            url = f"{settings.production_api_url}/api/v1/validate/production"
            response = await self.http_client.post(
                url, json=order_input.production_requirements.model_dump()
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            self.logger.error(f"Production validation API error: {str(e)}")
            return {
                "status": "FAIL",
                "capacity_available": False,
                "schedule_conflicts": True,
                "estimated_start_date": None,
                "bottlenecks": [f"API Error: {str(e)}"],
            }

    async def validate_compliance(self, order_input: OrderInput) -> Dict[str, Any]:
        """
        Validate compliance via Compliance API.

        Args:
            order_input: Order input data

        Returns:
            Compliance validation result
        """
        try:
            url = f"{settings.compliance_api_url}/api/v1/validate/compliance"
            request_data = {
                "order_id": order_input.order_id,
                "policies_to_verify": ["POL-001", "POL-002", "POL-003"],
                "standards_to_check": ["ISO-9001", "ISO-14001"],
                "order_data": {
                    "total_value": sum(float(item.total) for item in order_input.items),
                    "customer_id": order_input.customer_id,
                },
            }
            response = await self.http_client.post(url, json=request_data)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            self.logger.error(f"Compliance validation API error: {str(e)}")
            return {
                "status": "FAIL",
                "policies_verified": [],
                "standards_met": [],
                "violations": [f"API Error: {str(e)}"],
            }

    async def execute_validation(self, order_input: OrderInput) -> ValidationResult:
        """
        Execute complete order validation workflow with agent coordination.

        This method implements A2A protocol for agent communication and coordination.

        Args:
            order_input: Order input data

        Returns:
            Complete validation result
        """
        try:
            self.logger.info(f"Starting validation for order: {order_input.order_id}")

            # Execute all validations in parallel (agent coordination)
            customer_result, inventory_result, production_result, compliance_result = (
                await asyncio.gather(
                    self.validate_customer_eligibility(order_input),
                    self.validate_inventory(order_input),
                    self.validate_production(order_input),
                    self.validate_compliance(order_input),
                )
            )

            # Parse validation results
            from shared.models import (
                CustomerEligibility,
                ResourceAvailability,
                ProductionFeasibility,
                ComplianceStatus,
            )

            customer_eligibility = CustomerEligibility(**customer_result)
            resource_availability = ResourceAvailability(**inventory_result)
            production_feasibility = ProductionFeasibility(**production_result)
            compliance_status = ComplianceStatus(**compliance_result)

            # Create validation report
            validation_report = ValidationReport(
                customer_eligibility=customer_eligibility,
                resource_availability=resource_availability,
                production_feasibility=production_feasibility,
                compliance_status=compliance_status,
            )

            # Collect flagged errors
            flagged_errors: List[FlaggedError] = []

            # Customer errors
            if customer_eligibility.status.value == "FAIL":
                for issue in customer_eligibility.issues:
                    error = FlaggedError(
                        error_code=format_error_code("CUSTOMER", len(flagged_errors) + 1),
                        category=ErrorCategory.CUSTOMER,
                        severity=ErrorSeverity.CRITICAL,
                        message=issue,
                        field="customer_data",
                        recommended_action="Review customer eligibility and credit status",
                    )
                    flagged_errors.append(error)

            # Resource errors
            if resource_availability.status.value == "FAIL":
                for material in resource_availability.missing_materials:
                    error = FlaggedError(
                        error_code=format_error_code("RESOURCE", len(flagged_errors) + 1),
                        category=ErrorCategory.RESOURCE,
                        severity=ErrorSeverity.MAJOR,
                        message=f"Material insufficient: {material}",
                        field="inventory_status",
                        recommended_action="Adjust quantity or reschedule order",
                    )
                    flagged_errors.append(error)

            # Production errors
            if production_feasibility.status.value == "FAIL":
                for bottleneck in production_feasibility.bottlenecks:
                    error = FlaggedError(
                        error_code=format_error_code("PRODUCTION", len(flagged_errors) + 1),
                        category=ErrorCategory.PRODUCTION,
                        severity=ErrorSeverity.MAJOR,
                        message=bottleneck,
                        field="production_requirements",
                        recommended_action="Reschedule or adjust production parameters",
                    )
                    flagged_errors.append(error)

            # Compliance errors
            if compliance_status.status.value == "FAIL":
                for violation in compliance_status.violations:
                    error = FlaggedError(
                        error_code=format_error_code("COMPLIANCE", len(flagged_errors) + 1),
                        category=ErrorCategory.COMPLIANCE,
                        severity=ErrorSeverity.CRITICAL,
                        message=violation,
                        field="compliance",
                        recommended_action="Address compliance violations before proceeding",
                    )
                    flagged_errors.append(error)

            # Determine overall validation status
            all_passed = all(
                [
                    customer_eligibility.status.value == "PASS",
                    resource_availability.status.value == "PASS",
                    production_feasibility.status.value == "PASS",
                    compliance_status.status.value == "PASS",
                ]
            )

            validation_status = (
                ValidationStatus.APPROVED
                if all_passed
                else ValidationStatus.REJECTED
            )

            # Determine customer service routing
            cs_routing_required = not all_passed
            cs_priority = None
            cs_queue = None

            if cs_routing_required:
                # Determine priority based on error severity
                max_severity = "MINOR"
                for error in flagged_errors:
                    if error.severity == ErrorSeverity.CRITICAL:
                        max_severity = "CRITICAL"
                        break
                    elif error.severity == ErrorSeverity.MAJOR and max_severity != "CRITICAL":
                        max_severity = "MAJOR"

                cs_priority = PriorityLevel(
                    determine_priority(max_severity, len(flagged_errors))
                )
                cs_queue = "CS-QUEUE-001"

            customer_service_routing = CustomerServiceRouting(
                required=cs_routing_required,
                queue_id=cs_queue,
                priority=cs_priority,
                reason=(
                    f"Validation failed with {len(flagged_errors)} error(s)"
                    if cs_routing_required
                    else None
                ),
            )

            # Create final validation result
            result = ValidationResult(
                order_id=order_input.order_id,
                validation_status=validation_status,
                validated_at=datetime.utcnow(),
                validation_report=validation_report,
                flagged_errors=flagged_errors,
                customer_service_routing=customer_service_routing,
            )

            self.logger.info(
                f"Validation completed for order {order_input.order_id}: "
                f"status={validation_status}, errors={len(flagged_errors)}"
            )

            return result

        except Exception as e:
            self.logger.error(
                f"Error in validation workflow: {str(e)}", exc_info=True
            )
            raise

    async def close(self) -> None:
        """Close HTTP client."""
        await self.http_client.aclose()


# Standalone function for use in API
async def validate_order(order_input: OrderInput) -> ValidationResult:
    """
    Validate order using the workflow.

    Args:
        order_input: Order input data

    Returns:
        Validation result
    """
    workflow = OrderValidationWorkflow()
    try:
        result = await workflow.execute_validation(order_input)
        return result
    finally:
        await workflow.close()
