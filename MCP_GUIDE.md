# 🔌 MCP Server Guide - Order Validation System

## What is MCP?

**Model Context Protocol (MCP)** is an open protocol that standardizes how AI applications connect to external data sources and tools. It was created by Anthropic to enable AI assistants like Claude to interact with various systems.

Think of MCP as a universal adapter that lets AI models:
- Call functions/tools in your application
- Read data from your systems
- Access contextual information
- Execute workflows

---

## 🎯 What the Order Validation MCP Server Provides

### 📍 5 Tools (Functions AI Can Call)

| Tool | Purpose | Input | Output |
|------|---------|-------|--------|
| `validate_order_tool` | Complete order validation workflow | Order data dict | Validation result |
| `check_customer_eligibility` | Customer validation only | Customer data | Eligibility status |
| `check_inventory_availability` | Inventory check only | Inventory data | Availability status |
| `check_production_capacity` | Production validation only | Production data | Capacity status |
| `check_compliance` | Compliance check only | Compliance data | Compliance status |

### 📚 2 Resources (Data AI Can Read)

| Resource | Purpose |
|----------|---------|
| `validation://schema` | JSON schema for order structure |
| `validation://endpoints` | List of API endpoints |

### 💬 1 Prompt (Guidance for AI)

| Prompt | Purpose |
|--------|---------|
| `validation_guidelines` | Validation rules and decision criteria |

---

## 🚀 Quick Start

### Step 1: Install FastMCP

```bash
pip install fastmcp
```

### Step 2: Start the MCP Server

```bash
cd "/Users/su20531967/Desktop/validate order/order_validation_system"
source venv/bin/activate
python mcp/server.py
```

The server runs in **stdio mode** (standard input/output) which allows MCP clients to communicate with it.

---

## 💻 Usage Methods

### Method 1: Use with Claude Desktop (Recommended)

**Step 1: Install Claude Desktop**
- Download from: https://claude.ai/download
- Install the application

**Step 2: Configure MCP Server**

Create or edit the configuration file:

**Location (macOS):**
```
~/Library/Application Support/Claude/claude_desktop_config.json
```

**Location (Windows):**
```
%APPDATA%\Claude\claude_desktop_config.json
```

**Configuration:**
```json
{
  "mcpServers": {
    "order-validation": {
      "command": "python3",
      "args": [
        "/Users/su20531967/Desktop/validate order/order_validation_system/mcp/server.py"
      ],
      "env": {
        "PYTHONPATH": "/Users/su20531967/Desktop/validate order/order_validation_system"
      }
    }
  }
}
```

**Step 3: Restart Claude Desktop**

**Step 4: Use the Tools**

In Claude Desktop, you can now ask:

```
"Please validate this order using the validate_order_tool:
{
  'order_id': 'ORD-12345',
  'customer_id': 'CUST-001',
  'customer_data': {
    'customer_id': 'CUST-001',
    'credit_status': 'GOOD',
    'account_status': 'ACTIVE'
  },
  'items': [
    {
      'product_id': 'PROD-001',
      'product_name': 'Widget',
      'quantity': 100,
      'unit_price': '50.00',
      'discount': '0.00',
      'total': '5000.00'
    }
  ],
  'inventory_status': {
    'material_availability': [],
    'resource_availability': []
  },
  'production_requirements': {
    'capacity': 100,
    'schedule': '2025-12-02T10:00:00',
    'estimated_duration': 24,
    'equipment_required': []
  }
}"
```

Claude will automatically:
1. Call the `validate_order_tool`
2. Execute the validation workflow
3. Return the results to you

---

### Method 2: Use with VS Code (Continue Extension)

**Step 1: Install Continue Extension**
- Open VS Code
- Install "Continue" extension from marketplace

**Step 2: Configure MCP Server**

Edit `.continue/config.json`:

```json
{
  "mcpServers": [
    {
      "name": "order-validation",
      "command": "python3 /Users/su20531967/Desktop/validate\\ order/order_validation_system/mcp/server.py"
    }
  ]
}
```

**Step 3: Use in Continue Chat**

Ask Continue to validate orders using the available tools.

---

### Method 3: Use Programmatically (Python)

```python
import asyncio
from datetime import datetime

async def validate_order_example():
    # Import the MCP tool
    import sys
    sys.path.insert(0, '/Users/su20531967/Desktop/validate order/order_validation_system')
    from mcp.server import validate_order_tool
    
    # Prepare order data
    order_data = {
        "order_id": "ORD-12345",
        "customer_id": "CUST-001",
        "order_date": datetime.utcnow().isoformat(),
        "items": [
            {
                "product_id": "PROD-001",
                "product_name": "Widget",
                "quantity": 100,
                "unit_price": "50.00",
                "discount": "0.00",
                "total": "5000.00"
            }
        ],
        "customer_data": {
            "customer_id": "CUST-001",
            "credit_status": "GOOD",
            "account_status": "ACTIVE",
            "risk_score": "0.2"
        },
        "inventory_status": {
            "material_availability": [],
            "resource_availability": []
        },
        "production_requirements": {
            "capacity": 100,
            "schedule": datetime.utcnow().isoformat(),
            "estimated_duration": 24,
            "equipment_required": ["PROD-LINE-1"]
        }
    }
    
    # Call the tool
    result = await validate_order_tool(order_data)
    
    print(f"Validation Status: {result.get('validation_status')}")
    print(f"Order ID: {result.get('order_id')}")
    
    return result

# Run the example
asyncio.run(validate_order_example())
```

---

### Method 4: Use with Cursor Editor

**Step 1: Configure MCP**

Edit `~/.cursor/mcp_settings.json`:

```json
{
  "servers": {
    "order-validation": {
      "command": ["python3", "/Users/su20531967/Desktop/validate order/order_validation_system/mcp/server.py"]
    }
  }
}
```

**Step 2: Use in Cursor Chat**

Ask Cursor AI to validate orders using the MCP tools.

---

## 📋 Example Tool Calls

### Example 1: Validate Complete Order

**Tool:** `validate_order_tool`

**Input:**
```json
{
  "order_id": "ORD-12345",
  "customer_id": "CUST-001",
  "items": [...],
  "customer_data": {...},
  "inventory_status": {...},
  "production_requirements": {...}
}
```

**Output:**
```json
{
  "order_id": "ORD-12345",
  "validation_status": "APPROVED",
  "validated_at": "2025-12-01T10:00:00",
  "validation_report": {
    "customer_eligibility": {...},
    "resource_availability": {...},
    "production_feasibility": {...},
    "compliance_status": {...}
  },
  "flagged_errors": [],
  "customer_service_routing": {
    "required": false
  }
}
```

---

### Example 2: Check Customer Only

**Tool:** `check_customer_eligibility`

**Input:**
```json
{
  "customer_id": "CUST-001",
  "credit_status": "GOOD",
  "account_status": "ACTIVE",
  "risk_score": "0.2"
}
```

**Output:**
```json
{
  "status": "PASS",
  "credit_status": "GOOD",
  "warranty_valid": true,
  "ai_confidence_score": "0.95",
  "issues": []
}
```

---

### Example 3: Get Validation Schema

**Resource:** `validation://schema`

**Returns:** Complete JSON schema for the OrderInput model

---

### Example 4: Get Validation Guidelines

**Prompt:** `validation_guidelines`

**Returns:** Text with validation rules and decision criteria

---

## 🔧 Troubleshooting

### MCP Server Not Starting

**Problem:** Server won't start
**Solution:**
```bash
# Check Python path
which python3

# Install dependencies
pip install fastmcp pydantic

# Try running directly
cd mcp
python3 server.py
```

### Claude Desktop Not Seeing Tools

**Problem:** Tools don't appear in Claude Desktop
**Solutions:**
1. Check configuration file path
2. Restart Claude Desktop completely
3. Verify Python path in config is correct
4. Check for JSON syntax errors in config

### Import Errors

**Problem:** Module not found errors
**Solution:**
```json
{
  "mcpServers": {
    "order-validation": {
      "command": "python3",
      "args": ["/full/path/to/mcp/server.py"],
      "env": {
        "PYTHONPATH": "/full/path/to/order_validation_system"
      }
    }
  }
}
```

---

## 📊 MCP Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    AI Assistant                             │
│              (Claude Desktop, etc.)                         │
└────────────────────┬────────────────────────────────────────┘
                     │ MCP Protocol (stdio)
                     ▼
┌─────────────────────────────────────────────────────────────┐
│                MCP Server (FastMCP)                         │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐ │
│  │  Tools                                               │ │
│  │  • validate_order_tool                              │ │
│  │  • check_customer_eligibility                       │ │
│  │  • check_inventory_availability                     │ │
│  │  • check_production_capacity                        │ │
│  │  • check_compliance                                 │ │
│  └──────────────────────────────────────────────────────┘ │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐ │
│  │  Resources                                           │ │
│  │  • validation://schema                              │ │
│  │  • validation://endpoints                           │ │
│  └──────────────────────────────────────────────────────┘ │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐ │
│  │  Prompts                                            │ │
│  │  • validation_guidelines                            │ │
│  └──────────────────────────────────────────────────────┘ │
└────────────────────┬────────────────────────────────────────┘
                     │ HTTP/API Calls
                     ▼
┌─────────────────────────────────────────────────────────────┐
│           Order Validation System APIs                      │
│  • Customer API (8001)                                      │
│  • Inventory API (8002)                                     │
│  • Production API (8003)                                    │
│  • Compliance API (8004)                                    │
│  • SAP Read API (8005)                                      │
└─────────────────────────────────────────────────────────────┘
```

---

## 🎓 Key Concepts

### Tools
Functions that AI can call to perform actions. Each tool has:
- **Name**: Unique identifier
- **Description**: What it does
- **Input schema**: Expected parameters
- **Output schema**: Return value structure

### Resources
Data sources that AI can read. Resources have:
- **URI**: Unique identifier (e.g., `validation://schema`)
- **Content**: The actual data
- **MIME type**: Data format

### Prompts
Pre-written text that provides context or guidance to AI. Useful for:
- Explaining business rules
- Providing decision criteria
- Giving examples

---

## 🚦 Next Steps

1. **Start the MCP server**: `cd mcp && python3 server.py`
2. **Configure Claude Desktop** with the server
3. **Test by asking Claude** to validate an order
4. **Explore the tools** by asking Claude what's available
5. **Read the code** in `mcp/server.py` to understand how it works

---

## 📚 Additional Resources

- **FastMCP Documentation**: https://github.com/jlowin/fastmcp
- **MCP Protocol Spec**: https://spec.modelcontextprotocol.io/
- **Anthropic MCP Guide**: https://www.anthropic.com/news/model-context-protocol
- **Claude Desktop**: https://claude.ai/download

---

## 🎉 Summary

The MCP Server provides a standardized way for AI assistants to:
- ✅ Validate complete orders via `validate_order_tool`
- ✅ Check individual validation aspects (customer, inventory, production, compliance)
- ✅ Access validation schemas and guidelines
- ✅ Get API endpoint information

This enables conversational AI-powered order validation where you can simply ask Claude or other AI assistants to validate orders and they'll automatically use the right tools!
