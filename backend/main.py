import os
import asyncio
import orjson
from typing import Any, Dict, List, Optional

import httpx
import google.generativeai as genai
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse


class ChatRequest(BaseModel):
    prompt: str
    application: Optional[str] = None
    trigger: Optional[str] = None
    model: Optional[str] = None


class Agent:
    def __init__(self) -> None:
        load_dotenv()
        self.mcp_base_url = os.getenv("CAST_MCP_BASE_URL", "").rstrip("/") + "/"
        self.cast_api_key = os.getenv("CAST_API_KEY", "")
        self.gemini_api_key = os.getenv("GEMINI_API_KEY", "")
        self.default_model = os.getenv("DEFAULT_MODEL", "gemini-1.5-pro")
        self.default_application = os.getenv("DEFAULT_APPLICATION", "")
        if not self.gemini_api_key:
            raise RuntimeError("Missing GEMINI_API_KEY")
        genai.configure(api_key=self.gemini_api_key)
        self.http = httpx.AsyncClient(timeout=httpx.Timeout(30.0))

    def _tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "stats",
                "description": "Get basic stats for an application",
                "parameters": {
                    "type": "object",
                    "properties": {"application": {"type": "string"}},
                    "required": ["application"],
                },
            },
            {
                "name": "architectural_graph",
                "description": "Get architectural graph nodes or links for an application",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "application": {"type": "string"},
                        "mode": {"type": "string", "enum": ["nodes", "links"]},
                        "level": {
                            "type": "string",
                            "enum": [
                                "layer",
                                "component",
                                "sub-component",
                                "technology-category",
                                "element-type",
                            ],
                        },
                        "layout": {
                            "type": "string",
                            "enum": [
                                "spring",
                                "kamada_kawai",
                                "spectral",
                                "shell",
                                "none",
                            ],
                        },
                    },
                    "required": ["application"],
                },
            },
            {
                "name": "transactions",
                "description": "List transactions for an application",
                "parameters": {
                    "type": "object",
                    "properties": {"application": {"type": "string"}, "filters": {"type": "string"}},
                    "required": ["application"],
                },
            },
            {
                "name": "transaction_details",
                "description": "Get transaction graph details for an application by id",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "application": {"type": "string"},
                        "id": {"type": "string"},
                        "focus": {
                            "type": "string",
                            "enum": [
                                "complexity",
                                "insights",
                                "nodes",
                                "links",
                                "graph",
                                "type_graph",
                                "complexity_graph",
                                "documents",
                                "summary",
                            ],
                        },
                        "focus_size": {"type": "integer"},
                    },
                    "required": ["application", "id"],
                },
            },
            {
                "name": "objects",
                "description": "Search objects by filters for an application",
                "parameters": {
                    "type": "object",
                    "properties": {"application": {"type": "string"}, "filters": {"type": "string"}},
                    "required": ["application"],
                },
            },
            {
                "name": "api_inventory",
                "description": "List APIs or get API graph by id",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "application": {"type": "string"},
                        "id": {"type": "string"},
                        "name": {"type": "string"},
                        "type": {"type": "string"},
                        "method": {"type": "string"},
                    },
                    "required": ["application"],
                },
            },
        ]

    async def _cast_get(self, path: str, params: Dict[str, Any]) -> Dict[str, Any]:
        headers = {"x-api-key": self.cast_api_key}
        url = f"{self.mcp_base_url}{path.lstrip('/')}"
        r = await self.http.get(url, headers=headers, params=params)
        if r.status_code >= 400:
            raise HTTPException(status_code=r.status_code, detail=r.text)
        return r.json()

    async def _execute_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        if name == "stats":
            return await self._cast_get("imaging/linux/stats", {"application": arguments["application"]})
        if name == "architectural_graph":
            params = {"application": arguments["application"]}
            if "mode" in arguments:
                params["mode"] = arguments["mode"]
            if "level" in arguments:
                params["level"] = arguments["level"]
            if "layout" in arguments:
                params["layout"] = arguments["layout"]
            return await self._cast_get("imaging/linux/architectural_graph", params)
        if name == "transactions":
            params = {"application": arguments["application"]}
            if "filters" in arguments and arguments["filters"]:
                params["filters"] = arguments["filters"]
            return await self._cast_get("imaging/linux/transactions", params)
        if name == "transaction_details":
            params = {"application": arguments["application"], "id": arguments["id"]}
            if "focus" in arguments:
                params["focus"] = arguments["focus"]
            if "focus_size" in arguments:
                params["focus_size"] = arguments["focus_size"]
            return await self._cast_get("imaging/linux/transaction_details", params)
        if name == "objects":
            params = {"application": arguments["application"]}
            if "filters" in arguments and arguments["filters"]:
                params["filters"] = arguments["filters"]
            return await self._cast_get("imaging/linux/objects", params)
        if name == "api_inventory":
            params = {"application": arguments["application"]}
            if "id" in arguments and arguments["id"]:
                params["id"] = arguments["id"]
            if "name" in arguments and arguments["name"]:
                params["name"] = arguments["name"]
            if "type" in arguments and arguments["type"]:
                params["type"] = arguments["type"]
            if "method" in arguments and arguments["method"]:
                params["method"] = arguments["method"]
            return await self._cast_get("imaging/linux/api_inventory", params)
        raise HTTPException(status_code=400, detail=f"Unknown tool {name}")

    def _system_instructions(self, trigger: Optional[str]) -> str:
        base = (
            "You are an Architectural Intelligence Agent. Use CAST data to synthesize "
            "professional architecture documents with clear sections, bullet points, and "
            "Mermaid diagrams for flows and components."
        )
        if trigger == "HLD":
            return base + " Produce a High-Level Design focusing on context, components, integration, risks, and assumptions."
        if trigger == "LLD":
            return base + " Produce a Low-Level Design focusing on class-level interactions, sequence diagrams, data models, and configuration."
        if trigger == "BRD":
            return base + " Produce a Business Requirements Document focusing on objectives, scope, stakeholders, requirements, and KPIs."
        return base

    async def chat(self, req: ChatRequest) -> str:
        application = req.application or self.default_application
        if not application:
            raise HTTPException(status_code=400, detail="Missing application")
        model_name = req.model or self.default_model
        model = genai.GenerativeModel(model_name=model_name, tools=self._tools())
        messages: List[Dict[str, Any]] = [
            {"role": "user", "parts": [{"text": self._system_instructions(req.trigger)}]},
            {"role": "user", "parts": [{"text": f"Application: {application}."}]},
            {"role": "user", "parts": [{"text": req.prompt}]},
        ]
        response = await asyncio.to_thread(model.generate_content, messages)
        while True:
            tool_calls: List[Dict[str, Any]] = []
            for cand in response.candidates or []:
                for part in cand.content.parts or []:
                    if getattr(part, "function_call", None):
                        fc = part.function_call
                        args = {}
                        if getattr(fc, "args", None):
                            args = dict(fc.args)
                        tool_calls.append({"name": fc.name, "args": args})
            if not tool_calls:
                break
            tool_outputs: List[Dict[str, Any]] = []
            for call in tool_calls:
                data = await self._execute_tool(call["name"], call["args"])
                tool_outputs.append({
                    "function_response": {
                        "name": call["name"],
                        "response": {"result": data},
                    }
                })
            messages.extend(tool_outputs)
            response = await asyncio.to_thread(model.generate_content, messages)
        text = ""
        for cand in response.candidates or []:
            if cand.content and cand.content.parts:
                for p in cand.content.parts:
                    if getattr(p, "text", None):
                        text += p.text
        if not text:
            raise HTTPException(status_code=500, detail="Empty response")
        return text

    async def sse_subscribe(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> EventSourceResponse:
        async def event_generator():
            headers = {"x-api-key": self.cast_api_key}
            url = f"{self.mcp_base_url}{endpoint.lstrip('/')}"
            async with httpx.AsyncClient(timeout=httpx.Timeout(60.0)) as client:
                with client.stream("GET", url, headers=headers, params=params or {}) as r:
                    for chunk in r.iter_text():
                        yield {"event": "message", "data": chunk}
        return EventSourceResponse(event_generator())


app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

agent = Agent()


@app.post("/chat")
async def chat(req: ChatRequest) -> Dict[str, Any]:
    result = await agent.chat(req)
    return {"markdown": result}


@app.get("/health")
async def health() -> Dict[str, Any]:
    return {"status": "ok"}


@app.get("/cast/sse")
async def cast_sse(endpoint: str, application: Optional[str] = None) -> EventSourceResponse:
    params = {}
    if application:
        params["application"] = application
    return await agent.sse_subscribe(endpoint, params)

