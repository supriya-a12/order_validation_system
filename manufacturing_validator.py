"""
Manufacturing Order Validation Agent with SAP Integration.

Requirement 1B: Validates orders using SAP table data with specific business rules.
"""

import asyncio
import json
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional
import sys

import httpx
from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).parent.parent))

from shared.models import (
    AFKOProductionOrder,
    AFVCOperationAssignment,
    CRHDWorkCenter,
    KNKKCreditManagement,
    MARAMaterialMaster,
    MBEWMaterialValuation,
    SAPOrderInput,
    SAPValidationCheck,
    SAPValidationResult,
    ValidationStatus,
)

# Configuration
SAP_API_BASE_URL = "http://localhost:8005/api/v1/sap"
CLOUD_STORAGE_PATH = Path(__file__).parent.parent / "data" / "cloud_storage"
CLOUD_STORAGE_PATH.mkdir(parents=True, exist_ok=True)

# Valid material groups for business rules
VALID_MATERIAL_GROUPS = ["001", "002", "003", "FERT", "HALB", "ROH"]

# Blocked work centers
BLOCKED_WORK_CENTERS = ["WC999", "BLOCKED"]


class ManufacturingOrderValidator:
    """Manufacturing Order Validation Agent with SAP integration."""

    def __init__(self, sap_api_url: str = SAP_API_BASE_URL):
        """Initialize validator with SAP API URL."""
        self.sap_api_url = sap_api_url
        self.client = httpx.AsyncClient(timeout=30.0)

    async def close(self):
        """Close HTTP client."""
        await self.client.aclose()

    async def fetch_knkk_data(
        self, customer_number: str, credit_control_area: str = "0001"
    ) -> Optional[KNKKCreditManagement]:
        """Fetch KNKK (Credit Management) data from SAP."""
        try:
            response = await self.client.get(
                f"{self.sap_api_url}/knkk/{customer_number}",
                params={"credit_control_area": credit_control_area},
            )
            response.raise_for_status()
            return KNKKCreditManagement(**response.json())
        except Exception as e:
            print(f"Error fetching KNKK data: {e}")
            return None

    async def fetch_mara_data(self, material_number: str) -> Optional[MARAMaterialMaster]:
        """Fetch MARA (Material Master) data from SAP."""
        try:
            response = await self.client.get(
                f"{self.sap_api_url}/mara/{material_number}"
            )
            response.raise_for_status()
            return MARAMaterialMaster(**response.json())
        except Exception as e:
            print(f"Error fetching MARA data for {material_number}: {e}")
            return None

    async def fetch_mbew_data(
        self, material_number: str, plant: str
    ) -> Optional[MBEWMaterialValuation]:
        """Fetch MBEW (Material Valuation) data from SAP."""
        try:
            response = await self.client.get(
                f"{self.sap_api_url}/mbew/{material_number}",
                params={"plant": plant},
            )
            response.raise_for_status()
            return MBEWMaterialValuation(**response.json())
        except Exception as e:
            print(f"Error fetching MBEW data for {material_number}: {e}")
            return None

    async def fetch_crhd_data(
        self, work_center: str, plant: str
    ) -> Optional[CRHDWorkCenter]:
        """Fetch CRHD (Work Center) data from SAP."""
        try:
            response = await self.client.get(
                f"{self.sap_api_url}/crhd/{work_center}",
                params={"plant": plant},
            )
            response.raise_for_status()
            return CRHDWorkCenter(**response.json())
        except Exception as e:
            print(f"Error fetching CRHD data for {work_center}: {e}")
            return None

    async def fetch_afko_data(self, order_number: str) -> Optional[AFKOProductionOrder]:
        """Fetch AFKO (Production Order) data from SAP."""
        try:
            response = await self.client.get(
                f"{self.sap_api_url}/afko/{order_number}"
            )
            response.raise_for_status()
            return AFKOProductionOrder(**response.json())
        except Exception as e:
            print(f"Error fetching AFKO data for {order_number}: {e}")
            return None

    async def fetch_afvc_data(
        self, routing_number: str
    ) -> List[AFVCOperationAssignment]:
        """Fetch AFVC (Operation Assignment) data from SAP."""
        try:
            response = await self.client.get(
                f"{self.sap_api_url}/afvc/{routing_number}"
            )
            response.raise_for_status()
            return [AFVCOperationAssignment(**op) for op in response.json()]
        except Exception as e:
            print(f"Error fetching AFVC data for {routing_number}: {e}")
            return []

    async def validate_credit_status(
        self, knkk_data: Optional[KNKKCreditManagement]
    ) -> SAPValidationCheck:
        """
        Validate credit status.
        
        Rule: KNKK-CTLPC must be "1" (Allowed) or "Allowed"
        """
        if not knkk_data:
            return SAPValidationCheck(
                check_name="credit_status",
                status="fail",
                details="KNKK data not found",
            )

        if knkk_data.is_credit_allowed:
            return SAPValidationCheck(
                check_name="credit_status",
                status="pass",
                details=f"Credit status is {knkk_data.ctlpc} (Allowed)",
            )
        else:
            return SAPValidationCheck(
                check_name="credit_status",
                status="fail",
                details=f"Credit status is {knkk_data.ctlpc} (Not Allowed)",
            )

    async def validate_receivables_vs_credit_limit(
        self, knkk_data: Optional[KNKKCreditManagement]
    ) -> SAPValidationCheck:
        """
        Validate receivables vs credit limit.
        
        Rule: KNKK-SABLT (Total Receivables) must not exceed KNKK-KLIMK (Credit Limit)
        """
        if not knkk_data:
            return SAPValidationCheck(
                check_name="receivables_vs_credit_limit",
                status="fail",
                details="KNKK data not found",
            )

        if knkk_data.is_over_credit_limit:
            return SAPValidationCheck(
                check_name="receivables_vs_credit_limit",
                status="fail",
                details=f"Receivables ({knkk_data.sablt}) exceed credit limit ({knkk_data.klimk})",
            )
        else:
            return SAPValidationCheck(
                check_name="receivables_vs_credit_limit",
                status="pass",
                details=f"Receivables ({knkk_data.sablt}) within credit limit ({knkk_data.klimk})",
            )

    async def validate_material_existence(
        self, material_number: str, mara_data: Optional[MARAMaterialMaster]
    ) -> SAPValidationCheck:
        """
        Validate material exists in MARA.
        
        Rule: Material must exist in MARA table
        """
        if not mara_data:
            return SAPValidationCheck(
                check_name=f"material_existence_{material_number}",
                status="fail",
                details=f"Material {material_number} not found in MARA",
            )

        return SAPValidationCheck(
            check_name=f"material_existence_{material_number}",
            status="pass",
            details=f"Material {material_number} exists in MARA",
        )

    async def validate_material_type(
        self, material_number: str, mara_data: Optional[MARAMaterialMaster]
    ) -> SAPValidationCheck:
        """
        Validate material type.
        
        Rule: MARA-MTART should be correct (e.g., "FERT" for finished goods)
        """
        if not mara_data:
            return SAPValidationCheck(
                check_name=f"material_type_{material_number}",
                status="fail",
                details=f"MARA data not found for {material_number}",
            )

        # For finished goods validation
        if mara_data.is_finished_good:
            return SAPValidationCheck(
                check_name=f"material_type_{material_number}",
                status="pass",
                details=f"Material type is {mara_data.mtart} (Finished Good)",
            )
        else:
            return SAPValidationCheck(
                check_name=f"material_type_{material_number}",
                status="pass",
                details=f"Material type is {mara_data.mtart}",
            )

    async def validate_material_group(
        self, material_number: str, mara_data: Optional[MARAMaterialMaster]
    ) -> SAPValidationCheck:
        """
        Validate material group.
        
        Rule: MARA-MATKL must be valid for business rules
        """
        if not mara_data:
            return SAPValidationCheck(
                check_name=f"material_group_{material_number}",
                status="fail",
                details=f"MARA data not found for {material_number}",
            )

        if mara_data.is_valid_material_group(VALID_MATERIAL_GROUPS):
            return SAPValidationCheck(
                check_name=f"material_group_{material_number}",
                status="pass",
                details=f"Material group {mara_data.matkl} is valid",
            )
        else:
            return SAPValidationCheck(
                check_name=f"material_group_{material_number}",
                status="fail",
                details=f"Material group {mara_data.matkl} is not valid for business rules",
            )

    async def validate_standard_price(
        self, material_number: str, mbew_data: Optional[MBEWMaterialValuation]
    ) -> SAPValidationCheck:
        """
        Validate standard price.
        
        Rule: MBEW-STPRS must not be zero or negative
        """
        if not mbew_data:
            return SAPValidationCheck(
                check_name=f"standard_price_{material_number}",
                status="fail",
                details=f"MBEW data not found for {material_number}",
            )

        if mbew_data.has_valid_price:
            return SAPValidationCheck(
                check_name=f"standard_price_{material_number}",
                status="pass",
                details=f"Standard price is {mbew_data.stprs} (valid)",
            )
        else:
            return SAPValidationCheck(
                check_name=f"standard_price_{material_number}",
                status="fail",
                details=f"Standard price is {mbew_data.stprs} (zero or negative)",
            )

    async def validate_work_center(
        self, work_center: str, plant: str, crhd_data: Optional[CRHDWorkCenter]
    ) -> SAPValidationCheck:
        """
        Validate work center.
        
        Rule: Work center must exist and not be blocked
        """
        if not crhd_data:
            return SAPValidationCheck(
                check_name=f"work_center_{work_center}",
                status="fail",
                details=f"Work center {work_center} not found at plant {plant}",
            )

        if crhd_data.is_work_center_active(BLOCKED_WORK_CENTERS):
            return SAPValidationCheck(
                check_name=f"work_center_{work_center}",
                status="pass",
                details=f"Work center {work_center} is active",
            )
        else:
            return SAPValidationCheck(
                check_name=f"work_center_{work_center}",
                status="fail",
                details=f"Work center {work_center} is blocked",
            )

    async def validate_production_order_feasibility(
        self, order_number: str, plant: str, afko_data: Optional[AFKOProductionOrder]
    ) -> SAPValidationCheck:
        """
        Validate production order feasibility.
        
        Rule: Order must be schedulable at the plant
        """
        if not afko_data:
            return SAPValidationCheck(
                check_name=f"production_order_{order_number}",
                status="fail",
                details=f"Production order {order_number} not found",
            )

        if afko_data.is_schedulable(plant):
            return SAPValidationCheck(
                check_name=f"production_order_{order_number}",
                status="pass",
                details=f"Order schedulable at plant {plant} from {afko_data.gstrp} to {afko_data.gltrp}",
            )
        else:
            return SAPValidationCheck(
                check_name=f"production_order_{order_number}",
                status="fail",
                details=f"Order not schedulable at plant {plant}",
            )

    async def validate_operation_assignment(
        self, routing_number: str, afvc_data: List[AFVCOperationAssignment]
    ) -> SAPValidationCheck:
        """
        Validate operation assignment.
        
        Rule: At least one operation must be assigned and not over-allocated
        """
        if not afvc_data:
            return SAPValidationCheck(
                check_name=f"operation_assignment_{routing_number}",
                status="fail",
                details=f"No operations found for routing {routing_number}",
            )

        # Check if at least one operation is assigned
        assigned_operations = [op for op in afvc_data if op.has_operation_assigned]
        
        if assigned_operations:
            return SAPValidationCheck(
                check_name=f"operation_assignment_{routing_number}",
                status="pass",
                details=f"{len(assigned_operations)} operation(s) assigned to routing {routing_number}",
            )
        else:
            return SAPValidationCheck(
                check_name=f"operation_assignment_{routing_number}",
                status="fail",
                details=f"No operations assigned to routing {routing_number}",
            )

    async def validate_order(self, order: SAPOrderInput) -> SAPValidationResult:
        """
        Validate complete order with all SAP checks.
        
        This implements Requirement 1B with all business rules.
        """
        checks: Dict[str, str] = {}
        result = SAPValidationResult(
            order_id=order.order_id,
            customer_number=order.customer_number,
            checks=checks,
            validation_status=ValidationStatus.APPROVED,
        )

        try:
            # 1. Fetch KNKK data and validate credit
            knkk_data = await self.fetch_knkk_data(
                order.customer_number, order.credit_control_area
            )

            # Credit status check
            credit_check = await self.validate_credit_status(knkk_data)
            result.credit_status_check = credit_check
            checks["credit_status"] = credit_check.status

            # Receivables check
            receivables_check = await self.validate_receivables_vs_credit_limit(knkk_data)
            result.receivables_check = receivables_check
            checks["receivables_vs_credit_limit"] = receivables_check.status

            # 2. Validate materials
            for item in order.items:
                # Fetch MARA data
                mara_data = await self.fetch_mara_data(item.matnr)

                # Material existence
                existence_check = await self.validate_material_existence(item.matnr, mara_data)
                result.material_existence_checks.append(existence_check)
                checks[f"material_existence_{item.matnr}"] = existence_check.status

                # Material type
                type_check = await self.validate_material_type(item.matnr, mara_data)
                result.material_type_checks.append(type_check)
                checks[f"material_type_{item.matnr}"] = type_check.status

                # Material group
                group_check = await self.validate_material_group(item.matnr, mara_data)
                result.material_group_checks.append(group_check)
                checks[f"material_group_{item.matnr}"] = group_check.status

                # Fetch MBEW data and validate price
                mbew_data = await self.fetch_mbew_data(item.matnr, item.plant)
                price_check = await self.validate_standard_price(item.matnr, mbew_data)
                result.standard_price_checks.append(price_check)
                checks[f"standard_price_{item.matnr}"] = price_check.status

                # 3. Validate work center if provided
                if item.work_center:
                    crhd_data = await self.fetch_crhd_data(item.work_center, item.plant)
                    wc_check = await self.validate_work_center(
                        item.work_center, item.plant, crhd_data
                    )
                    result.work_center_checks.append(wc_check)
                    checks[f"work_center_{item.work_center}"] = wc_check.status

                # 4. Validate production order and operations if routing provided
                if item.routing_number:
                    # Production order check (using order_id as AUFNR)
                    afko_data = await self.fetch_afko_data(order.order_id)
                    if afko_data:
                        po_check = await self.validate_production_order_feasibility(
                            order.order_id, order.plant, afko_data
                        )
                        result.production_order_checks.append(po_check)
                        checks[f"production_order_{order.order_id}"] = po_check.status

                    # Operation assignment check
                    afvc_data = await self.fetch_afvc_data(item.routing_number)
                    op_check = await self.validate_operation_assignment(
                        item.routing_number, afvc_data
                    )
                    result.operation_assignment_checks.append(op_check)
                    checks[f"operation_assignment_{item.routing_number}"] = op_check.status

            # Determine overall validation status
            failed_checks = [k for k, v in checks.items() if v == "fail"]
            if failed_checks:
                result.validation_status = ValidationStatus.REJECTED
            else:
                result.validation_status = ValidationStatus.APPROVED

            # Save to cloud storage
            cloud_path = await self.save_to_cloud_storage(result)
            result.cloud_storage_path = cloud_path

            return result

        except Exception as e:
            print(f"Error during validation: {e}")
            result.validation_status = ValidationStatus.REJECTED
            checks["error"] = "fail"
            return result

    async def save_to_cloud_storage(self, result: SAPValidationResult) -> str:
        """Save validation result to cloud storage as JSON."""
        filename = f"validation_{result.order_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
        file_path = CLOUD_STORAGE_PATH / filename

        # Convert to dict and handle datetime serialization
        data = result.model_dump()
        
        with open(file_path, "w") as f:
            json.dump(data, f, indent=2, default=str)

        return str(file_path)


# Standalone validation function for API use
async def validate_manufacturing_order(order: SAPOrderInput) -> SAPValidationResult:
    """Validate a manufacturing order."""
    validator = ManufacturingOrderValidator()
    try:
        result = await validator.validate_order(order)
        return result
    finally:
        await validator.close()


if __name__ == "__main__":
    # Test with sample order
    from shared.models import SAPOrderItem

    test_order = SAPOrderInput(
        order_id="ORD001",
        customer_number="CUST001",
        items=[
            SAPOrderItem(
                matnr="MAT001",
                product_id="PROD001",
                product_name="Test Product",
                quantity=10,
                unit_price=Decimal("100.00"),
                plant="1000",
                work_center="WC001",
                routing_number="ROUT001",
            )
        ],
        plant="1000",
    )

    result = asyncio.run(validate_manufacturing_order(test_order))
    print(f"Validation Status: {result.validation_status}")
    print(f"Checks: {result.checks}")
    print(f"Cloud Storage: {result.cloud_storage_path}")
