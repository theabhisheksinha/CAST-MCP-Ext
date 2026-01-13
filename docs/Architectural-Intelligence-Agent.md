# Architectural Intelligence Agent MVP

## Overview
- Dual-layer MVP connecting Chrome Extension UI to a FastAPI "Agent" that integrates CAST Imaging MCP with Gemini.
- Goal: Quick architectural documents on demand with CAST-backed insights and Mermaid diagrams.

## Architecture
- Extension (MV3 Side Panel)
  - Chat UI, quick actions, settings, Mermaid renderer.
  - Communicates with backend at http://localhost:8000.
- Backend (FastAPI)
  - Agent class orchestrates CAST MCP tool-calls and Gemini synthesis.
  - /chat endpoint returns Markdown with embedded Mermaid diagrams.

## Data Sources
- CAST MCP Server: application graphs, transactions, objects, stats.
- Gemini: synthesis, formatting, diagram generation.

## Setup
1. Create .env from backend/.env.example and fill values:
   - GEMINI_API_KEY
   - CAST_MCP_BASE_URL
   - CAST_API_KEY
   - DEFAULT_MODEL
   - DEFAULT_APPLICATION
2. Install dependencies:
   - pip install -r backend/requirements.txt
3. Run backend:
   - python -m uvicorn backend.main:app --port 8000
4. Load extension:
   - Open Chrome → Extensions → Developer Mode → Load Unpacked → select /extension.

## Security
- Store secrets in .env only.
- Do not commit keys.

## Usage
- Open the side panel.
- Configure backend URL, model, and default application in Settings.
- Use quick buttons to generate HLD/LLD/BRD.
- Ask free-form questions; responses render Markdown and Mermaid.

## Backend API
- POST /chat
  - body: { prompt, application?, trigger?, model? }
  - returns: { markdown }
- GET /health
- GET /cast/sse?endpoint=...&application=...

## CAST Tool-Calling
- Tools exposed to Gemini: stats, architectural_graph, transactions, transaction_details, objects, api_inventory.
- Agent executes tool calls against CAST MCP and feeds results back to Gemini.

## Document Guidance
- HLD: context, components, integrations, risks, assumptions; diagrams.
- LLD: classes, sequences, data models, configs; diagrams.
- BRD: objectives, scope, stakeholders, requirements, KPIs; diagrams.

## Extensibility
- Add more CAST tools and prompts.
- Enable streaming with SSE for long operations.
- Support alternative models.

## Testing
- Backend
  - Create and fill backend/.env using backend/.env.example.
  - Install: python -m pip install -r backend/requirements.txt
  - Run: python -m uvicorn backend.main:app --port 8000
  - Verify health: curl http://localhost:8000/health
  - Verify chat (PowerShell):
    - Invoke-RestMethod -Method Post -Uri http://localhost:8000/chat -ContentType 'application/json' -Body '{"prompt":"Generate HLD","application":"YourApp","trigger":"HLD"}'
- Chrome Extension
  - Chrome → Extensions → Enable Developer Mode → Load Unpacked → select /extension.
  - Click the extension icon to open the side panel.
  - Open Settings and set Backend URL to http://localhost:8000, choose model, set default application.
  - Use quick actions (Generate HLD/LLD/BRD) or type a prompt, confirm response renders with Mermaid diagrams.

## Troubleshooting
- Uvicorn not found: use python -m uvicorn backend.main:app --port 8000.
- CORS blocked: ensure Backend URL matches http://localhost:8000 in extension settings.
- Keys missing: ensure GEMINI_API_KEY and CAST_API_KEY are set in backend/.env.

## Chrome Installation (Step-by-Step)
1. Prepare backend
   - Ensure the backend is running locally on http://localhost:8000.
   - Confirm /health returns {"status":"ok"}.
2. Open Chrome Extensions page
   - Navigate to chrome://extensions.
   - Toggle "Developer mode" on (top-right).
3. Load the extension
   - Click "Load unpacked".
   - Select the folder: /extension.
4. Open the side panel
   - Click the extension icon in the toolbar.
   - If prompted, the side panel opens with the chat UI.
5. Configure Settings
   - Click "Settings" in the panel header.
   - Backend URL: http://localhost:8000
   - Model: gemini-1.5-pro (or gemini-1.5-flash)
   - Default Application: your CAST Imaging app (e.g., WebGoat_v3)
   - Save.

## Using the Extension
1. Quick Actions
   - Click "Generate HLD" to produce a High-Level Design based on CAST data.
   - "Generate LLD" for Low-Level Design.
   - "Generate BRD" for Business Requirements.
2. Free-form Chat
   - Type prompts in the input box (e.g., "Summarize key transactions for WebGoat_v3").
   - The agent may call CAST tools (stats, architectural graphs, transactions, etc.) and synthesize results.
3. Mermaid Diagrams
   - Any Mermaid code returned is rendered automatically.
   - Diagrams include component maps, sequence flows, and data interactions.
4. Adjust Settings
   - Change model or default application at any time.
   - Update backend URL if running on a different host/port.

## Uninstall / Update
- To update, simply reload the unpacked extension in chrome://extensions.
- To remove, click "Remove" in the extensions list.
